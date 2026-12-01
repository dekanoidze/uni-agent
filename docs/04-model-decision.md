# Model decision record (status: PROPOSED, awaiting user approval)

Date: 2026-12-01. Sources: Google AI Studio pricing and rate-limit pages, scriptbyai.com rate-limit tables (updated 2026-11-18), anbani.ge Georgian benchmarks, openclaw.ge re-run of the Kobaidze Georgian benchmark (2026-10-12), Gemma 4 docs (gemma.ai, Unsloth, Ollama library), Cohere docs, Azure for Students page.
Benchmarks are third-party, test different tasks, and none tests Georgian legal RAG. The spike on our own questions has the final say.

## The agent needs three separate model jobs

| Job | What it does | Decision |
|---|---|---|
| Embeddings | Turns each article and each question into a vector so search can find similar meaning | **Local**: BGE-M3 (568M parameters, MIT) or multilingual-e5-large-instruct (MIT). Compare both in the spike. |
| Reranker | Re-sorts the top retrieved articles | **Local** multilingual cross-encoder (optional; keep only if it improves citation accuracy). Cohere trial is a fallback (1,000 calls per month, 10 rerank requests per minute). |
| LLM (router, drafter, verifier) | Reads articles, writes the Georgian answer, checks claims | **Hosted Gemini** (see below). Local model only as an optional fallback. |

## Evidence for the LLM choice

Hosted:
- Gemini 3.8 Flash scored 0.88 average on the Kobaidze Georgian language benchmark (numbers, verbs, translation, cloze, correction), run by openclaw.ge with minimal thinking, cost $0.40 for the full run of 287 questions. Same table: GPT-5.4 mini 0.60, Claude Haiku 4.5 0.48, DeepSeek V4 Pro (open weights) 0.67.
- Gemini 3.5 Flash-Lite on the anbani.ge decision benchmark: 67.3 overall; extraction 82.1, verification 75.1, routing 76.8, reasoning only 50.2. The cheap model is acceptable for routing and extraction but weak at reasoning.
- Free tier limits (per project): Flash-Lite 10 requests per minute, 500 per day. Stronger Flash models 5 per minute, 20 per day.

Local (this laptop: 16 GB RAM, RTX 3050 Ti Laptop, about 4 GB VRAM):
- Gemma 4 memory at 4-bit: E2B about 2.9 GB, E4B about 4.5 GB (Ollama download 6.6 GB and up), 12B about 6.7 GB (7 to 8 GB total memory recommended). Only E2B fits fully in 4 GB VRAM. 12B would partly offload to RAM and be slower.
- No Georgian benchmark found for Gemma 4. For Gemma 3 12B, the older INCLUDE Georgian multiple-choice benchmark gave 0.648, best of the open models measured there.
- Georgian-specialised small open models score low on the decision benchmark: Open-Jev 9B 49.4, Open-Jev 2B 21.6.
- Ollama defaults to a 4K context under 24 GB VRAM; RAG with several Georgian articles needs `num_ctx` raised.

## Proposal

1. **Primary LLM: Gemini API.** Key from https://aistudio.google.com/apikey.
2. **Two tiers of use:** Flash-Lite while building (500 requests per day, enough for development); Gemini 3.8 Flash for the final evaluation and the presentation. The free tier allows only 20 requests per day on 3.8 Flash, which is too little for a 50-question evaluation (about 200 calls), so this needs the paid tier with a small prepay, or another budget (see fallback).
3. **Embeddings and reranking: local**, free, unlimited, no network dependency.
4. **Fallback plan:** Azure for Students ($100, no card, GPT models, Georgian quality untested by us) if a payment method is not available for Gemini prepay.
5. **Local LLM:** optional. Only Gemma 4 E2B fits the GPU; test it only if the main pipeline is finished early. It is mainly a Q&A talking point (privacy, offline operation), not a quality choice.
6. **Provider-agnostic code:** one `LLM_PROVIDER` setting (`litellm` is in the course requirements) so a quota or outage means a config change, not a rewrite.

## Cost of Gemini prepay (from Google AI Studio pricing and billing pages, read 2026-12-01)

Facts:
- Minimum purchase is $5 (maximum $5,000). Credits expire after 12 months and are non-refundable.
- When the balance reaches $0, all keys on that billing account stop with HTTP 402 until credits are added. Billing has about 10 minutes of latency, so small overshoot is possible.
- Paid-tier prompts and responses are not used to improve Google products.
- The $300 Google Cloud welcome credit cannot be used for Gemini API usage (excluded since March 2026).
- Embedding via API is not needed (local embeddings), but for reference `gemini-embedding-2` text costs $0.20 per 1M tokens.

Prices per 1M tokens (input / output including thinking):

| Model | Input | Output | Note |
|---|---|---|---|
| Gemini 3.8 Flash | $0.75 | $3.75 | through 2026-12-31 |
| Gemini 3.8 Flash | $1.50 | $7.50 | from 2027-01-01 (price doubles) |
| Gemini 3.5 Flash-Lite | $0.30 | $2.50 | |
| Gemini 3.1 Flash-Lite | $0.25 | $1.50 | |

Estimate (assumption, not measured): one user question costs about 15,000 input tokens and 3,000 output tokens across router, drafter and verifier (Georgian text is token-heavy; output includes thinking). Real numbers must be measured in the spike.

| | 3.8 Flash (Dec 2026) | 3.8 Flash (from Jan 2027) | 3.5 Flash-Lite |
|---|---|---|---|
| Per question | about $0.02 | about $0.045 | about $0.012 |
| One 50-question eval run | about $1.10 | about $2.25 | about $0.60 |
| Questions bought by the $5 minimum | about 220 | about 110 | about 415 |

Suggested budget: develop on the free tier (Flash-Lite, 500 requests per day, $0). Pay only for the final stage: about 3 full evaluation runs plus rehearsal on 3.8 Flash is roughly $4 to $5 at December prices. Buy $10 for margin and keep at least $2 on demo day so keys do not stop with a 402. Leave auto-reload off. Not verified: whether your payment card is accepted for AI Studio billing in Georgia.

## DECISION (user, 2026-12-01 17:54): stay on the free tier, no prepay

Design consequences, so the free quotas are enough:

1. **One LLM call per question, not three.** The Constitution has 78 articles, so no router is needed (retrieval does the routing). The single call returns structured output: answer, cited article numbers, and a verbatim quote per citation.
2. **The verifier is plain code, not an LLM.** It checks that each quote appears word for word in the cited article's text and that the article number exists. Failure means retry (max 2) or refuse. Cost: $0, no quota used.
3. **The evaluation uses no LLM judge.** Metrics are computed in code: correct article cited (against our ground-truth labels), quote verified, correct refusal on unanswerable questions. Answer-text quality is checked by a small manual spot check.
4. **Cache every LLM response on disk** (keyed by prompt hash) so reruns of unchanged questions use zero quota.
5. **Quota plan.** A 50-question run is about 50 to 100 calls: fits one day on Flash-Lite (500 per day, 10 per minute). On the strong 3.8 Flash model (20 per day, 5 per minute) the same run is spread over 3 to 5 days, or limited to a 20-question subset for the model comparison.
6. **Demo day.** Do not spend the strong-model quota that day. Daily quota resets at midnight Pacific time, which is about 12:00 noon in Georgia in winter (my calculation, check in AI Studio). Pre-warm the cache with the demo questions and keep a recorded backup.
7. Azure for Students ($100, no card) stays as an optional second provider; local models stay optional.

Open question carried forward: Flash-Lite is weaker at reasoning (50.2 on the anbani decision benchmark). The spike measures whether it is good enough for single-call grounded answers on the Constitution.

## Risks
- Free-tier content may be used to improve Google products. Fine for public law text; not fine for real users' private questions. Paid tier removes this. Mention in Q&A.
- Free-tier daily caps and `429` errors during a live demo. Mitigation: response cache, retry with backoff, recorded backup demo.
- Benchmarks may not transfer to legal text. The 15-question spike compares Flash-Lite and 3.8 Flash on our Constitution questions.

## Key handling
- Keys live only in `.env` (git-ignored). Never paste a key into chat, code or docs. If one leaks, delete it in AI Studio and create a new one.
