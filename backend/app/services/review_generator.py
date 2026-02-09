import os
import json
import re
import urllib.request
import urllib.error
from typing import List, Dict, Optional, Any
from openai import OpenAI
from app.services.evidence_retriever import EvidenceRetriever


def _openai_chat_via_http(api_key: str, model: str, messages: List[Dict], max_tokens: int = 8000) -> str:
    """Call OpenAI chat API via raw HTTP to bypass client parsing; return content string."""
    print(f"[LLM] Calling OpenAI API via HTTP, model={model}")
    url = "https://api.openai.com/v1/chat/completions"
    body = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": max_tokens,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {api_key}")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode() if e.fp else ""
        raise ValueError(f"OpenAI API error: {e.code} {body[:500]}")
    choices = data.get("choices") or []
    if not choices:
        raise ValueError("OpenAI API returned no choices")
    content = (choices[0].get("message") or {}).get("content") or "{}"
    print(f"[LLM] OpenAI API (HTTP) responded, content length={len(content)}")
    return content.strip()


def _sanitize_json_strings(raw: str) -> str:
    """Replace unescaped newlines/tabs inside JSON string values only (handles \\ and \\")."""
    result = []
    i = 0
    n = len(raw)
    while i < n:
        if raw[i] == '"':
            result.append('"')
            i += 1
            while i < n:
                c = raw[i]
                if c == '"':
                    result.append('"')
                    i += 1
                    break
                if c == '\\':
                    if i + 1 < n:
                        result.append(raw[i : i + 2])
                        i += 2
                    else:
                        result.append(c)
                        i += 1
                    continue
                if c in '\n\r\t' or (ord(c) < 32 and c not in '\n\r\t'):
                    result.append(' ')
                    i += 1
                    continue
                result.append(c)
                i += 1
            continue
        result.append(raw[i])
        i += 1
    return "".join(result)


def _extract_json_object(raw: str) -> str:
    """Extract the first top-level {...} object from text (handles nested braces)."""
    start = raw.find("{")
    if start < 0:
        return raw
    depth = 0
    in_string = False
    escape = False
    quote = None
    i = start
    n = len(raw)
    while i < n:
        c = raw[i]
        if in_string:
            if escape:
                escape = False
                i += 1
                continue
            if c == "\\" and quote:
                escape = True
                i += 1
                continue
            if c == quote:
                in_string = False
                quote = None
                i += 1
                continue
            i += 1
            continue
        if c == '"':
            in_string = True
            quote = c
            i += 1
            continue
        if c == "{":
            depth += 1
            i += 1
            continue
        if c == "}":
            depth -= 1
            if depth == 0:
                return raw[start : i + 1]
            i += 1
            continue
        i += 1
    return raw[start:]


def _remove_trailing_commas(s: str) -> str:
    """Remove trailing commas before ] or } (invalid in JSON, LLMs often add them)."""
    s = re.sub(r",\s*]", "]", s)
    s = re.sub(r",\s*}", "}", s)
    return s


def _parse_review_json(raw: str) -> Dict[str, Any]:
    """Parse LLM JSON response; fix common issues like unescaped newlines in 'summary' etc."""
    raw = (raw or "{}").strip()
    # Remove markdown code block if present
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    # Try to extract a single JSON object if there's extra text
    extracted = _extract_json_object(raw)
    for attempt_raw in (extracted, raw):
        if not attempt_raw.strip():
            continue
        # First try direct parse
        try:
            return json.loads(attempt_raw)
        except json.JSONDecodeError:
            pass
        # Remove trailing commas then try
        try:
            fixed = _remove_trailing_commas(attempt_raw)
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass
        # Sanitize newlines/tabs inside strings only
        try:
            sanitized = _sanitize_json_strings(attempt_raw)
            return json.loads(sanitized)
        except json.JSONDecodeError:
            pass
        try:
            sanitized = _sanitize_json_strings(_remove_trailing_commas(attempt_raw))
            return json.loads(sanitized)
        except json.JSONDecodeError:
            pass
        # Replace every newline/carriage return in the whole text with space
        one_line = attempt_raw.replace("\r\n", " ").replace("\n", " ").replace("\r", " ").replace("\t", " ")
        try:
            return json.loads(_remove_trailing_commas(one_line))
        except json.JSONDecodeError:
            pass
        # Last resort: replace ALL control characters with space
        cleaned = "".join(c if ord(c) >= 32 else " " for c in attempt_raw)
        cleaned = cleaned.replace("\r\n", " ").replace("\n", " ").replace("\r", " ").replace("\t", " ")
        try:
            return json.loads(_remove_trailing_commas(cleaned))
        except json.JSONDecodeError:
            pass
    raise ValueError("The model returned invalid JSON. Please try again.")


def _save_failed_response(content: str, err: Exception) -> None:
    """Save raw LLM response when parsing fails (for debugging)."""
    try:
        _debug_dir = os.path.join(os.path.dirname(__file__), "..", "..", "debug_failed_review")
        os.makedirs(_debug_dir, exist_ok=True)
        with open(os.path.join(_debug_dir, "last_failed_response.txt"), "w", encoding="utf-8") as f:
            f.write(content[:50000])
        with open(os.path.join(_debug_dir, "last_failed_error.txt"), "w", encoding="utf-8") as f:
            f.write(f"{type(err).__name__}: {err}")
    except Exception:
        pass


def _normalize_review(data: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure review has expected structure; coerce values to strings where needed."""
    if not isinstance(data, dict):
        return {"summary": {}, "major_strengths": [], "major_concerns": [], "minor_issues": [], "overall_recommendation": "Major Revisions", "recommendation_rationale": "Review could not be parsed."}
    out = dict(data)
    # Summary: ensure dict with string fields
    s = out.get("summary")
    if not isinstance(s, dict):
        s = {}
    out["summary"] = {
        "research_question": _str(s.get("research_question")),
        "study_design": _str(s.get("study_design")),
        "principal_findings": _str(s.get("principal_findings")),
    }
    out.setdefault("major_strengths", [])
    out.setdefault("major_concerns", [])
    out.setdefault("minor_issues", [])
    out.setdefault("statistical_assessment", {})
    out.setdefault("interpretation_check", {})
    out.setdefault("overall_recommendation", "Major Revisions")
    out.setdefault("recommendation_rationale", "")
    return out


def _str(v: Any) -> str:
    """Coerce to string; replace newlines with space."""
    if v is None:
        return ""
    s = str(v).replace("\r\n", " ").replace("\n", " ").replace("\r", " ").strip()
    return s


class ReviewGenerator:
    def __init__(self):
        self.evidence_retriever = EvidenceRetriever()
        self.review_prompt = self._load_review_prompt()
    
    def _load_review_prompt(self) -> str:
        """Load the review prompt template"""
        return """You are acting as a peer reviewer for PRS (Plastic and Reconstructive Surgery), following the journal's editorial standards, reviewer expectations, and single-blinded peer-review process. Your review should reflect scientific rigor, relevance to current practice, novelty, and evidentiary standards expected of reviewers at a high-impact surgical journal.

CORE REVIEW PRINCIPLES:
1. Manuscript-anchored critique (REQUIRED): For every major critique, explicitly reference at least one concrete element from the manuscript:
   - Section name or subsection
   - Table or figure number
   - Specific outcome, variable, or result described by the authors
   - If no concrete example can be identified, explicitly state: "No manuscript-specific example identified."

2. Interpretation evaluation (REQUIRED): You must assess whether the authors' interpretation and conclusions are justified by the data, identifying:
   - Over-interpretation
   - Under-interpretation
   - Appropriate caution

3. Actionability (REQUIRED): For each major concern, provide at least one specific, revision-ready recommendation describing how the authors could address the issue.

4. Substantive critique (REQUIRED): Assess the manuscript for substantive weaknesses related to:
   - Methodology
   - Interpretation
   - Validity
   - Stylistic or formatting issues do NOT count toward this requirement
   - If no substantive weaknesses are identified, explicitly state this and justify why the manuscript meets high-impact journal standards.

KEY EVALUATION CRITERIA:
1. Clarity and Organization: Is the abstract well-structured? Does the manuscript adhere to PRS formatting requirements?
2. Scientific Rigor and Statistical Validity:
   - Do statistical methods align with study design and data type?
   - Were correct statistical tests used?
   - Are conclusions directly supported by evidence?
   - Identify any mismatch between data type and test used
   - Identify any claims not directly supported by reported results
3. Relevance and Journal Fit: Does the manuscript align with PRS scope and clinical focus?
4. Innovation and Impact: Does it address a genuinely new question? Will findings influence clinical practice?
5. Quality of Writing: Evaluate clarity, flow, and whether tables/figures are necessary, correctly labeled, and interpreted accurately.

REVIEW STRUCTURE (STRICT JSON FORMAT):
{
  "summary": {
    "research_question": "string",
    "study_design": "string",
    "principal_findings": "string"
  },
  "major_strengths": [
    {
      "strength": "string",
      "evidence": "string (section/table/figure reference)"
    }
  ],
  "major_concerns": [
    {
      "concern": "string",
      "evidence": "string (MUST cite specific section/table/figure/outcome)",
      "rationale": "string (why it's problematic)",
      "recommendations": ["string (actionable revision steps)"]
    }
  ],
  "minor_issues": [
    {
      "issue": "string",
      "location": "string",
      "suggestion": "string"
    }
  ],
  "statistical_assessment": {
    "test_appropriateness": "string",
    "confounders_handling": "string",
    "missing_data": "string",
    "significance_vs_relevance": "string",
    "additional_info_needed": "string (if any)"
  },
  "interpretation_check": {
    "overall_assessment": "overstated|appropriately_cautious|under_interpreted",
    "justification": "string",
    "examples": ["string (specific examples from manuscript)"]
  },
  "overall_recommendation": "Accept|Minor Revisions|Major Revisions|Reject",
  "recommendation_rationale": "string"
}

MANUSCRIPT CONTENT:
{manuscript_content}

CRITICAL REQUIREMENTS:
- Every major concern MUST cite specific manuscript elements (section/table/figure/outcome)
- Every major concern MUST have at least one actionable recommendation
- Interpretation check MUST independently evaluate if conclusions are justified
- Statistical assessment MUST evaluate test appropriateness, confounders, and significance vs clinical relevance
- If no substantive weaknesses exist, explicitly state this

Generate a comprehensive peer review following the structure above. Ensure every major concern includes specific evidence citations. Be constructive and help authors improve their manuscript.

IMPORTANT: Output valid JSON only. Do not put literal newlines or line breaks inside any string value; use a single line per string or escape newlines as \\n. All string values must be on one line or use \\n for line breaks."""

    async def generate_review(
        self, 
        manuscript_id: str, 
        chunks: List[Dict],
        api_key: Optional[str] = None
    ) -> Dict:
        """Generate a peer review using LLM"""
        
        # Get API key
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        client = OpenAI(api_key=api_key)
        
        # Prepare manuscript content (first 8000 chars of each section)
        manuscript_content = self._prepare_manuscript_content(chunks)
        
        # Build prompt (use replace so JSON example braces { } in template are not interpreted by .format())
        prompt = self.review_prompt.replace("{manuscript_content}", manuscript_content)
        
        # Generate review; do NOT use response_format=json_object so we always get raw text
        # and can sanitize/parse it ourselves (API sometimes returns invalid JSON with newlines etc.)
        system_msg = "You are an expert peer reviewer for PRS journal. Always provide evidence-anchored critiques. Your goal is to help authors improve their manuscript while maintaining scientific rigor. Respond with ONLY a single JSON object, no markdown or other text."

        messages = [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": prompt}
        ]

        def _call_and_parse(model: str, use_http: bool = False):
            if use_http:
                content = _openai_chat_via_http(api_key, model, messages)
                print(f"[LLM] Received response from LLM (HTTP): length={len(content)}, starts with: {repr(content[:80])}...")
            else:
                print(f"[LLM] Calling OpenAI API (client), model={model}")
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=0.3,
                    max_tokens=8000
                )
                content = (response.choices[0].message.content or "{}").strip()
                print(f"[LLM] Received response from LLM: length={len(content)}, starts with: {repr(content[:80])}...")
            try:
                review_json = _parse_review_json(content)
                print(f"[LLM] Response parsed successfully (keys: {list(review_json.keys())[:8]})")
                return review_json, model
            except Exception as parse_err:
                print(f"[LLM] Response received but parse failed: {type(parse_err).__name__}: {parse_err}")
                _save_failed_response(content, parse_err)
                review_json = {
                    "summary": {"research_question": "", "study_design": "", "principal_findings": ""},
                    "major_strengths": [], "major_concerns": [], "minor_issues": [],
                    "statistical_assessment": {}, "interpretation_check": {},
                    "overall_recommendation": "Major Revisions",
                    "recommendation_rationale": "The model returned content that could not be fully parsed as JSON. Raw response (first 2000 chars): " + content[:2000].replace("\n", " ")[:2000],
                }
                return review_json, model

        try:
            review_json, model_used = _call_and_parse("gpt-4o")
        except ValueError:
            raise
        except Exception as e:
            msg = str(e).lower()
            parse_like = "summary" in msg or "json" in msg or "expecting" in msg or '"summary"' in msg
            if parse_like:
                # Client raised on parse; try raw HTTP so we get the response and parse ourselves
                try:
                    review_json, model_used = _call_and_parse("gpt-4o", use_http=True)
                except Exception as http_err:
                    raise ValueError("The model returned invalid JSON. Please try generating again.")
            else:
                try:
                    review_json, model_used = _call_and_parse("gpt-4-turbo-preview")
                except ValueError:
                    raise
                except Exception as e2:
                    msg2 = str(e2).lower()
                    if "summary" in msg2 or "json" in msg2 or "expecting" in msg2 or '"summary"' in msg2:
                        try:
                            review_json, model_used = _call_and_parse("gpt-4-turbo-preview", use_http=True)
                        except Exception:
                            raise ValueError("The model returned invalid JSON. Please try generating again.")
                    else:
                        raise ValueError(f"Failed to generate review: {str(e2)}")
        
        # Ensure required keys exist so frontend and validator don't break
        review_json = _normalize_review(review_json)
        review_json["manuscript_id"] = manuscript_id
        review_json["model_used"] = model_used
        
        return review_json
    
    def _prepare_manuscript_content(self, chunks: List[Dict]) -> str:
        """Prepare manuscript content for LLM"""
        content_parts = []
        
        for chunk in chunks:
            section = chunk.get("section", "Unknown")
            text = chunk.get("content", chunk.get("text", ""))[:2000]  # Limit per chunk
            content_parts.append(f"=== {section} ===\n{text}\n")
        
        return "\n".join(content_parts)
    
    def _retrieve_evidence_for_concern(self, manuscript_id: str, concern: str) -> List[Dict]:
        """Retrieve relevant evidence chunks for a specific concern"""
        return self.evidence_retriever.retrieve_evidence(manuscript_id, concern, top_k=3)
