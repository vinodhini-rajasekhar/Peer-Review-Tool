# LLM Implementation in PRS Peer Review

This document explains how the Large Language Model (LLM) is used to generate peer reviews and what was implemented in the code.

---

## 1. Where the LLM is Used

The LLM is used **only for generating the peer review**. The flow is:

```
User uploads PDF → Backend extracts text & chunks → User clicks "Generate Review"
  → Backend calls LLM with manuscript text + instructions
  → LLM returns a JSON review
  → Backend parses, validates, scores, and returns it to the frontend
```

**Relevant files:**

- **`backend/app/main.py`** – API route `POST /api/review` gets `manuscript_id`, loads chunks, calls `review_generator.generate_review()`, then validates and scores the review.
- **`backend/app/services/review_generator.py`** – All LLM logic: prompt, API call, response parsing, normalization.

---

## 2. End-to-End Flow

### Step 1: Request hits the API

- **`main.py`** `generate_review()`:
  - Loads chunks for the given `manuscript_id` from the PDF processor.
  - Builds an evidence index (for possible future use).
  - Calls `review_generator.generate_review(manuscript_id, chunks)`.
  - Runs `validator.validate_review(review)` and `validator.calculate_score(review, validation_results)`.
  - Returns `ReviewResponse(review, validation_results, score)`.

### Step 2: Prepare input for the LLM

- **`review_generator.py`**:
  - Reads **API key** from `request.api_key` or `OPENAI_API_KEY` in `.env`.
  - **`_prepare_manuscript_content(chunks)`**:
    - For each chunk: takes `section` name and up to 2000 chars of `content` (or `text`).
    - Builds one string: `"=== SectionName ===\n...text...\n"` for each section.
  - **Prompt** = fixed template (PRS instructions + JSON schema) with one placeholder: `{manuscript_content}`.
  - Template is filled with **`.replace("{manuscript_content}", manuscript_content)`** (not `.format()`), so the JSON example in the template is not treated as Python format placeholders.

### Step 3: Call the LLM

Two ways to call the API:

1. **OpenAI Python client (default)**  
   - `client.chat.completions.create(model="gpt-4o", messages=..., temperature=0.3, max_tokens=8000)`.  
   - No `response_format={"type": "json_object"}` so we always get **raw text** and parse it ourselves (avoids client-side JSON errors on malformed output).

2. **Raw HTTP fallback**  
   - If the client raises an error that looks like a JSON/parse error (e.g. message contains `"summary"`, `"json"`, `"expecting"`), we retry with **`_openai_chat_via_http()`**:  
   - `POST https://api.openai.com/v1/chat/completions` with the same `messages`, `model`, `temperature`, `max_tokens`.  
   - We read the response body ourselves and take `choices[0].message.content`.  
   - This bypasses any parsing inside the OpenAI client so we can still get a string and run our own parser.

**Models tried (in order):**

- First: `gpt-4o`.
- If that fails with a non–parse-like error: `gpt-4-turbo-preview`.
- If the client fails with a parse-like error: same model again via HTTP (`gpt-4o` or `gpt-4-turbo-preview`).

**Messages sent:**

- **System:** Short instruction to be a PRS peer reviewer and to respond with **only** a single JSON object (no markdown).
- **User:** The long prompt (PRS principles + JSON schema + manuscript content + “output valid JSON only…”).

### Step 4: Parse the LLM response (robust JSON)

The model often returns JSON that is slightly invalid (newlines inside strings, trailing commas, markdown fences). So we **do not** rely on a single `json.loads()`.

**`_parse_review_json(raw)`** does (in order):

1. Strip and, if present, remove markdown fences (e.g. ` ```json ... ``` `).
2. **`_extract_json_object(raw)`** – find the first `{` and the matching `}` (respecting strings and `\"`), and use that substring as the candidate JSON.
3. For both the extracted substring and the full `raw`, try several strategies:
   - `json.loads(attempt_raw)`
   - Remove trailing commas before `]` or `}` then `json.loads(...)`
   - **`_sanitize_json_strings(attempt_raw)`** – inside double-quoted strings only, replace unescaped newlines/tabs/control chars with space (leave `\"` and `\\` intact), then parse
   - Combine trailing-comma removal + sanitize, then parse
   - Replace every newline/tab in the whole string with space, remove trailing commas, parse
   - Replace all control characters (e.g. `ord(c) < 32`) with space, remove trailing commas, parse

If all attempts fail, we raise `ValueError("The model returned invalid JSON. Please try again.")`.

**Helper functions:**

- **`_sanitize_json_strings(raw)`** – Walks the string; inside `"..."` (respecting `\"` and `\\`) replaces newlines/tabs/control chars with space.
- **`_extract_json_object(raw)`** – Returns the first top-level `{ ... }` so that extra text before/after doesn’t break parsing.
- **`_remove_trailing_commas(s)`** – Removes `,` immediately before `]` or `}`.

### Step 5: When parsing fails (fallback review)

If **any** exception happens during **parsing** (e.g. `_parse_review_json` raises or the caller catches it), we **do not** fail the whole request. We build a **minimal review** object:

- `summary`, `major_strengths`, `major_concerns`, `minor_issues`, `statistical_assessment`, `interpretation_check`, `overall_recommendation`, `recommendation_rationale`.
- `recommendation_rationale` is set to a message like: “The model returned content that could not be fully parsed as JSON. Raw response (first 2000 chars): ...” so the user still sees that the model responded.

We also call **`_save_failed_response(content, err)`** so the raw response and error are written to `backend/debug_failed_review/` for debugging.

### Step 6: Normalize and return

- **`_normalize_review(review_json)`**  
  - Ensures the object has the expected keys and types (e.g. `summary` is a dict with `research_question`, `study_design`, `principal_findings`; lists and other fields have defaults).  
  - **`_str(v)`** is used so string fields don’t contain raw newlines (replaced with space).

- We then set `review_json["manuscript_id"]` and `review_json["model_used"]` and return this dict to `main.py`, which adds validation and score and sends the final `ReviewResponse` to the frontend.

---

## 3. What Was Done / Fixed in Code

| What | Where | Why |
|------|--------|-----|
| **Prompt built with `.replace()` not `.format()`** | `review_generator.py` | The prompt template contains a JSON example with `{` and `}`. Using `.format(manuscript_content=...)` made Python treat those as format placeholders and raised `KeyError: '\n  "summary"'`. |
| **No `response_format=json_object`** | Same | So we always get plain text from the API and parse it ourselves. Avoids the OpenAI client raising on malformed JSON. |
| **Robust JSON parsing** | `_parse_review_json`, `_sanitize_json_strings`, `_extract_json_object`, `_remove_trailing_commas` | LLM often returns newlines inside strings, trailing commas, or extra text; standard `json.loads()` would fail. Multiple strategies maximize the chance of a valid review object. |
| **HTTP fallback** | `_openai_chat_via_http()` + logic in `generate_review()` | If the OpenAI client throws an error that looks like a parse/JSON error, we retry the same (or fallback) model via raw HTTP and then parse the response ourselves. |
| **Fallback “minimal review” on parse failure** | Inside `_call_and_parse()` | User still gets a response: a minimal review with the raw model output in `recommendation_rationale` instead of a generic “review failed” with no content. |
| **Debug save on parse failure** | `_save_failed_response()` | Writes last failed response and error to `backend/debug_failed_review/` so we can inspect what the model returned. |
| **Normalization** | `_normalize_review()`, `_str()` | Guarantees structure and safe strings for the frontend and validator; avoids crashes or bad display. |
| **Logging** | `print("[LLM] ...")` in `review_generator.py` | So we can see in the server log when the API is called, when a response is received, and when parsing succeeds or fails. |
| **Friendly errors** | `main.py` + `review_generator.py` | Parse-like errors are turned into a clear message (“Review could not be parsed. Please try generating again.”) and, where appropriate, 400 instead of 500. |

---

## 4. Summary

- **LLM role:** Generate a single JSON peer review from manuscript text + PRS instructions.
- **API:** OpenAI Chat Completions (`gpt-4o` first, then `gpt-4-turbo-preview` or HTTP fallback).
- **Input:** System message + one user message (prompt with `{manuscript_content}` replaced by sectioned manuscript text).
- **Output:** Raw text → robust JSON parse → normalize → add `manuscript_id` / `model_used` → validate & score in `main.py` → return to frontend.
- **Robustness:** Multiple parse strategies, HTTP fallback when the client fails, minimal review + debug save when parsing still fails, and normalization so the rest of the app always gets a consistent structure.
