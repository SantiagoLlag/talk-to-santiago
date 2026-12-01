# ADR 0001: Retrieve the knowledge base instead of injecting it

Status: proposed (branch `rag-kb-retrieval`, not deployed)
Date: 2026-12-01

## Context

Each agent (EN and ES) runs on claude-sonnet-5 with temperature 0.3 and max_tokens 600. Up to and including version `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0` (EN) and `agtvrsn_6401m7ds52g8f75s3bk2sjajjygs` (ES), every turn sends:

- a system prompt of about 23,000 characters, which carries facts, a demo catalog, a hook list and a long "claims you don't make" list;
- the `open_demo` tool definition;
- all 13 knowledge base documents in `usage_mode: prompt`, about 39,000 to 43,000 characters.

RAG is configured but off. An earlier attempt to enable it returned zero chunks because no RAG index was ever computed for the documents (`index: []`). The workaround was to inject the whole KB.

Live conversations read on 2026-12-01 (4 conversations, 12 LLM turns) show:

- **Cached prefix size.** The prefix is about 23,200 to 26,300 tokens on the platform's tokenizer, which is well above the chars/4 estimate of about 17,000.
- **Caching works in some sessions only.**
  - In 7 of the 12 turns the prefix was read from cache.
  - In 5 turns it was written again in full. This includes every turn of a text-only conversation, where it never hit, and one mid-conversation miss in a voice session.
- **Billing.** Cost follows `initiated_generation`. In the sessions read, that was roughly 3 times the irreversible figure because of speculative generations, so each of them re-sends the prefix. In one 4-turn session, cache writes were $0.217 of a $0.262 LLM cost.
- **Conditional facts.** In one session the agent volunteered a gated fact (the Deployment Strategist LATAM role) with no trigger, and the evaluator scored it as a success. Having every fact in context does not, by itself, keep gated facts gated.

## Decision

1. **Always-present core.** Add a short core document per language, `00-core-{en,es}.md`, under 2,400 characters, in `usage_mode: prompt`. It holds:
   - the identity line;
   - the career timeline;
   - education and certification;
   - the roles he is looking for;
   - how his work is described;
   - what can be opened on the page.
2. **Retrieve the rest.** Rewrite the other 13 documents per language as self-contained "question? answer" sections of about 300 to 600 characters, with the same 68 sections in EN and ES. Put them in `usage_mode: auto`.
   - Ledger `Source:` lines and header metadata are no longer uploaded. That traceability now lives in `build/kb/_sources.json`.
   - The "claims you don't make" list became positive facts inside the relevant sections.
3. **Turn on RAG** with these settings:
   - `multilingual_e5_large_instruct`;
   - 4 chunks, `max_documents_length` 5,000;
   - `max_vector_distance` 0.55. This is a starting value that still has to be calibrated (see the runbook).
4. **Prompt and tool description.**
   - Rewrite each system prompt to under 10,000 characters, keeping EN and ES structurally identical.
   - Move the demo catalog into the `open_demo` tool description, which is identical in both configs.
   - Replace the "call first" and "say it's open" wording with a single rule: announce in the future tense, call the tool in the same turn, and say nothing after it.
5. **What stays in the prompt.** The five conditional disclosures stay in the prompt, with their exact triggers.
   - **Prompt only.** Four of them are not in the KB:
     - the unfinished degree;
     - "20% was the best case";
     - still at Sotheby's;
     - the Praise Gap test-run results.

     If they were retrievable, a nearby query would put the fact in front of the model without its trigger, and the live sample shows the gate is already fragile.
   - **Gate in the prompt, content in the KB.** The ElevenLabs candidacy is the exception. Its content (why ElevenLabs, the 90-day plan, the role) stays in retrievable document 08, because the agent needs it to answer once the condition is met. Only the gate is in the prompt. This is the main leakage risk of the change.

## The strongest case for the previous design

Injecting everything has three real advantages:

- **No retrieval misses.** Every fact is always visible, so the agent cannot say "I don't have that" about something it does have.
- **No retrieval latency.** There is no embedding or vector-search step before the first token.
- **Cheapest if the prefix is cached.** A cache read of about 25k tokens at about $0.22/M costs less than half a cent per turn, and the static prefix never changes inside a session.

Why it did not hold:

- **Caching is not reliable here.**
  - The text-only session missed on every turn.
  - One voice session missed mid-conversation.
  - Speculative generations multiply whatever the prefix costs.

  A cache write of about 25k tokens at about $2.75/M is roughly 12 times a cache read, so each miss costs the price of many hits.
- **The prompt was doing the KB's job badly.** About 23k characters of rules mixed with facts and blacklists made the rules that matter less salient. TTS-H-06, the agent claiming a demo is open before calling the tool, is one symptom. The blacklist also listed false claims next to true ones.
- **The miss risk can be measured before going live.** A retrieval set (`build/evals/retrieval.{en,es}.jsonl`, 112 queries per language) covers all 68 sections. A gate on the real platform index comes before publishing.

## Measurements from the files

- Characters are measured with Python `len()` on the files; tokens are estimated as chars/4.
- The tool row is the full `open_demo` JSON object.
- The static block B for "after" is prompt + tool + core, plus a full 1,250-token retrieval (5,000 characters) on every turn, which is the worst case.
- Cumulative input uses Cum(N) = N·(B + f + u) + (u + a)·N(N−1)/2, with f = 56, u = 25, a = 80.

| Per turn | EN before | EN after | ES before | ES after |
|---|---|---|---|---|
| System prompt, chars (tokens) | 22,930 (5,732) | 9,942 (2,486) | 23,005 (5,751) | 9,997 (2,499) |
| Tool definition | 2,362 (590) | 2,924 (731) | 2,362 (590) | 2,924 (731) |
| KB in prompt | 42,822 (10,706) | 1,844 (461) | 39,417 (9,854) | 1,952 (488) |
| Retrieved KB (max) | 0 | 5,000 (1,250) | 0 | 5,000 (1,250) |
| Static block B, tokens | 17,028 | 4,928 (−71%) | 16,196 | 4,968 (−69%) |
| Cum(10) | 175,820 | 54,810 (−69%) | 167,495 | 55,218 (−67%) |
| Cum(20) | 362,140 | 120,120 (−67%) | 345,490 | 120,935 (−65%) |
| Cum(40) | 766,280 | 282,240 (−63%) | 732,980 | 283,870 (−61%) |

These are estimates from the files. The live tokenizer counted the "before" prefix at about 23k to 26k tokens, not 17k, so the absolute values are low. The ratio is the useful part.

The tool definition grows by about 560 characters because it now carries the demo catalog and the CV and poem behaviors. That text used to be in the prompt.

Lexical baseline: `python3 build/evals/check_retrieval.py`. This uses BM25, not the platform retriever.

| Language | Recall@4 | MRR |
|---|---|---|
| EN | 0.941 | 0.846 |
| ES | 0.941 | 0.882 |

The weakest query kinds are ASR-noise queries and generic phrasings, such as "what tech stack" or "qué trae su currículum".

## Consequences

- The cached prefix becomes about 4,000 tokens instead of about 25,000, so a cache miss costs much less.
- Retrieved chunks change from turn to turn, so the retrieved part is not cached.
- Any fact that is not in core now depends on retrieval. A miss shows up as "I don't have that one" instead of an answer.
- There is a new dependency: the RAG index must exist and be ready for every `auto` document before an agent version that uses it is published.
- The fact-check evaluator in the test suite judges claims against "its knowledge base". With retrieval, the evaluator may only see the retrieved chunks. Check this when the suite first runs on the branch.

## Pending live measurement (pendiente de medir en vivo)

Rows marked pending have not been measured. The filled rows come from the first run on a non-live branch of the EN agent (`docs/rag-rollout-results-en.md`); that run did not pass the publishing bar, so this ADR stays proposed.

| Metric | Baseline (measured, 2026-12-01 sample) | After |
|---|---|---|
| LLM TTFB p50 | 0.41 s EN deployed version (3 turns); 0.31 to 1.71 s across all 12 turns | pendiente de medir en vivo |
| Retrieval latency per turn | not applicable (RAG off); not exposed per turn | pendiente de medir en vivo |
| TTF audio since silence | 0.77 to 2.24 s (10 voice turns) | pendiente de medir en vivo |
| Cache-read fraction of input | 7 of 12 turns hit | pendiente de medir en vivo |
| Recall@4 on the platform index | not applicable | EN branch, 2026-12-01: 0.913 (MRR 0.820), 69 answerable queries, 62 of 68 sections hit; platform chunks span 1 to 5 sections |
| Unanswerable queries with 0 chunks under the threshold | not applicable | EN branch, 2026-12-01: 0 of 10 at 0.55; distances are compressed (unanswerable top-1 0.075 to 0.118 vs answerable 0.046 to 0.116), so no threshold separates them |
| Existing suite pass rate (42 cases) | no full 42-case run recorded on the live version (last run: 3/3 partial) | EN branch, 2026-12-01: 37/42 (R 12/14, G 7/8, D 6/6, H 4/5, T 6/7, B 2/2); re-run of the 5 failures: G15 passed, 4 failed again |

Rollout and rollback: `docs/runbook-rag-rollout.md`.
