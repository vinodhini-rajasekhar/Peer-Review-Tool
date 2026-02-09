# RAG vs Context Window for This Project

## What each approach does

| Approach | How it works | What the LLM sees |
|----------|--------------|--------------------|
| **Context window (current)** | We take all manuscript chunks, cap each section at 2,000 chars, and put that full text (plus instructions) in one prompt. One API call. | The whole manuscript (truncated per section) in a single request. |
| **RAG** | We build an index (e.g. embeddings + FAISS). For the review, we *retrieve* only the most relevant chunks (e.g. by query or by section) and put *those* in the prompt. | A *subset* of the manuscript chosen by retrieval. |

---

## For this project: **context window is better**

### 1. Peer review is holistic

A good review needs to connect:

- Abstract vs methods vs results vs discussion  
- Whether conclusions are supported by the data  
- Whether methods match the research question  

So the model needs to see **multiple sections together**, not just “the most similar chunks” to one query. With **context window**, we send every section (capped at 2k chars each), so the model always has the full structure. With **RAG**, retrieval might emphasize one part (e.g. methods) and under-represent others (e.g. discussion), which can hurt consistency and interpretation.

### 2. Manuscript size usually fits

Typical papers:

- ~5–10 sections (Abstract, Intro, Methods, Results, Discussion, etc.)  
- 2,000 chars per section → ~10k–20k chars of manuscript (~2.5k–5k tokens)  
- Plus ~2k tokens for instructions → total input well under 128k tokens  

So we don’t *need* to shrink the input; the current per-section cap already keeps us within the context window. RAG would only be necessary if manuscripts were so long that we couldn’t fit a representative part of every section.

### 3. Simplicity and reliability

- **Context window:** One prompt, one API call, no retrieval logic. Easy to reason about and debug.  
- **RAG:** Extra pieces (embeddings, index, query design, chunk selection). If retrieval misses an important section, the review can be wrong or incomplete. For a holistic review, that risk is real.

### 4. When RAG would be better

RAG is a better fit when:

- The document is **too long** to fit in context (e.g. long theses, books).  
- The task is **focused** (e.g. “answer from the methods section only”) and retrieval can reliably fetch the right parts.  
- You explicitly want **evidence grounding** by retrieving chunks that support each claim (e.g. “cite the passage that supports this concern”).  

We don’t have (1); (2) doesn’t match “review the whole paper”; (3) could be added later on top of context window (e.g. “for this concern, retrieve supporting passages”) but isn’t required for the current design.

---

## Recommendation

- **Use context window (current design)** as the main way to feed the manuscript to the LLM: all sections, 2k chars per section, one prompt.  
- **Keep the existing EvidenceRetriever** for possible future use (e.g. “retrieve evidence for this concern” after the review is generated, or for a different feature).  
- **Consider RAG only if** you later support very long manuscripts (e.g. >50 pages) and need to select which parts to send; then you could use RAG to choose a subset of sections/chunks while still trying to preserve coverage of abstract, methods, results, discussion.

**Short answer:** for this project, **context window is better** than RAG: it matches the holistic nature of peer review, keeps the pipeline simple, and fits typical manuscript lengths. RAG is more appropriate for very long documents or for targeted, retrieval-based tasks.
