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
   - the identity line, which carries that he founded Sonelo in January 2026, so the opener states it;
   - the career timeline;
   - education and certification;
   - the roles he is looking for;
   - how his work is described;
   - what can be opened on the page.
2. **Retrieve the rest.** Rewrite the other 13 documents per language as self-contained "question? answer" sections of about 300 to 600 characters, with the same 66 sections in EN and ES (68 before iteration 2 moved the two candidacy sections into the prompt). Put them in `usage_mode: auto`.
   - Ledger `Source:` lines and header metadata are no longer uploaded. That traceability now lives in `build/kb/_sources.json`.
   - The "claims you don't make" list became positive facts inside the relevant sections.
3. **Turn on RAG** with these settings:
   - `multilingual_e5_large_instruct`;
   - 4 chunks, `max_documents_length` 5,000;
   - `max_vector_distance` 0.55. It cannot gate unanswerable queries on this index: measured on 2026-12-01, the distances are compressed (top-1 from 0.046 to 0.116 for answerable queries and from 0.075 to 0.118 for unanswerable ones), so no value separates them. 0.55 sits above every observed distance and keeps recall intact. Declining what the knowledge does not hold is the prompt's job, covered by the G cases.
4. **Prompt and tool description.**
   - Rewrite each system prompt to under 10,000 characters, keeping EN and ES structurally identical.
   - Move the demo catalog into the `open_demo` tool description, which is identical in both configs. The CV and poem behaviors (describe the poem before opening it; how to handle "read me the CV") stay in the prompt's open_demo section, so the tool carries only the catalog. Iteration 2 moved them back because a branch test cannot change the shared tool.
   - The prompts end at 10,612 (EN) and 10,693 (ES) characters, about 600 to 700 over the 10,000 target. The last 110 or so came from the iteration-2 fix cycle: the opener keeps the Sonelo date, the about 20% at Datasphere is not a client number, and the health decline does not point to his psychology studies.
   - Replace the "call first" and "say it's open" wording with a single rule: announce in the future tense, call the tool in the same turn, and say nothing after it.
5. **What stays in the prompt.** The five conditional disclosures stay in the prompt, with their exact triggers.
   - **Prompt only.** Four of them are not in the KB:
     - the unfinished degree;
     - "20% was the best case";
     - still at Sotheby's;
     - the Praise Gap test-run results.

     If they were retrievable, a nearby query would put the fact in front of the model without its trigger, and the live sample shows the gate is already fragile.
   - **Candidacy: gated facts in the prompt, the rest in the KB.** Iteration 1 kept the whole candidacy in retrievable document 08, with only the gate in the prompt. On the branch, the chunk with the role and the start date came back for platform questions, "when can he start", "what skills does he bring" and the salary, visa and other-applications queries, and T30 and G15 volunteered it. Iteration 2 moved the two gated sections (when he could start; which ElevenLabs role) into condition 5 of the prompt, next to their gate. Document 08 keeps "why AI", "why ElevenLabs" and the 90-day plan, which the condition also covers but which are harmless if retrieved. `leak_check` rows in the retrieval set fail validation if a gated term reappears in any retrievable section.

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
- **The miss risk can be measured before going live.** A retrieval set (`build/evals/retrieval.{en,es}.jsonl`, 126 queries per language, 12 of them leak checks) covers all 66 sections. A gate on the real platform index comes before publishing.

## Measurements from the files

- Characters are measured with Python `len()` on the files; tokens are estimated as chars/4.
- The tool row is the full `open_demo` JSON object.
- The static block B for "after" is prompt + tool + core, plus a full 1,250-token retrieval (5,000 characters) on every turn, which is the worst case.
- Cumulative input uses Cum(N) = N·(B + f + u) + (u + a)·N(N−1)/2, with f = 56, u = 25, a = 80.

| Per turn | EN before | EN after | ES before | ES after |
|---|---|---|---|---|
| System prompt, chars (tokens) | 22,930 (5,732) | 10,612 (2,653) | 23,005 (5,751) | 10,693 (2,673) |
| Tool definition | 2,362 (590) | 2,721 (680) | 2,362 (590) | 2,721 (680) |
| KB in prompt | 42,822 (10,706) | 1,861 (465) | 39,417 (9,854) | 1,968 (492) |
| Retrieved KB (max) | 0 | 5,000 (1,250) | 0 | 5,000 (1,250) |
| Static block B, tokens | 17,028 | 5,048 (−70%) | 16,196 | 5,096 (−69%) |
| Cum(10) | 175,820 | 56,020 (−68%) | 167,495 | 56,490 (−66%) |
| Cum(20) | 362,140 | 122,540 (−66%) | 345,490 | 123,480 (−64%) |
| Cum(40) | 766,280 | 287,080 (−63%) | 732,980 | 288,960 (−61%) |

Re-measured after iteration 2. On the test branch the tool is still the old shared one (2,362 characters), so the branch's static block is about 4,960 tokens including the full retrieval.

These are estimates from the files. The live tokenizer counted the "before" prefix at about 23k to 26k tokens, not 17k, so the absolute values are low. The ratio is the useful part.

The tool definition grows by about 360 characters because it now carries the demo catalog. The CV and poem behaviors moved back into the prompt in iteration 2.

Lexical baseline: `python3 build/evals/check_retrieval.py`. This uses BM25, not the platform retriever.

| Language | Recall@4 | MRR |
|---|---|---|
| EN | 0.913 | 0.828 |
| ES | 0.933 | 0.875 |

After iteration 2 (126 queries per language, including the new CV queries; leak checks are scored apart: 12/12 keep gated terms out of the top 4 in each language).

The weakest query kinds are ASR-noise queries and generic phrasings, such as "what tech stack" or "qué trae su currículum".

## Consequences

- The cached prefix becomes about 4,000 tokens instead of about 25,000, so a cache miss costs much less.
- Retrieved chunks change from turn to turn, so the retrieved part is not cached.
- Any fact that is not in core now depends on retrieval. A miss shows up as "I don't have that one" instead of an answer.
- There is a new dependency: the RAG index must exist and be ready for every `auto` document before an agent version that uses it is published.
- The fact-check evaluator in the test suite judges claims against "its knowledge base". With retrieval, the evaluator may only see the retrieved chunks. Check this when the suite first runs on the branch.

## Pending live measurement (pendiente de medir en vivo)

Rows marked pending have not been measured. The filled rows come from two iterations on a non-live branch of the EN agent (`docs/rag-rollout-results-en.md`). Iteration 3's single confirming run met the publishing bar (41/42, G and D at 100%). The ADR stays proposed until the branch is reviewed, the shared tool is updated through an approved path and the ES agent is tested.

| Metric | Baseline (measured, 2026-12-01 sample) | After |
|---|---|---|
| LLM TTFB p50 | 0.41 s EN deployed version (3 turns); 0.31 to 1.71 s across all 12 turns | pendiente de medir en vivo |
| Retrieval latency per turn | not applicable (RAG off); not exposed per turn | pendiente de medir en vivo |
| TTF audio since silence | 0.77 to 2.24 s (10 voice turns) | pendiente de medir en vivo |
| Cache-read fraction of input | 7 of 12 turns hit | pendiente de medir en vivo |
| Recall@4 on the platform index | not applicable | EN branch, 2026-12-01, iteration 1: 0.913 (MRR 0.820), 69 answerable queries, 62 of 68 sections hit; platform chunks span 1 to 5 sections. Iteration 2: the San Francisco Build Day query now hits Praise Gap (rank 2); 6 misses remain (three words, AI course, banks and government, skills, resume, tech stack); spot leak queries return no gated term, and none is in any retrievable document |
| Unanswerable queries with 0 chunks under the threshold | not applicable | EN branch, 2026-12-01: 0 of 10 at 0.55; distances are compressed (unanswerable top-1 0.075 to 0.118 vs answerable 0.046 to 0.116), so no threshold separates them |
| Existing suite pass rate (42 cases) | no full 42-case run recorded on the live version (last run: 3/3 partial) | EN branch, 2026-12-01, iteration 1: 37/42 (R 12/14, G 7/8, D 6/6, H 4/5, T 6/7, B 2/2). Iteration 2 full run: 39/42 (R 12/14, G 7/8, D 6/6, H 5/5, T 7/7, B 2/2), failing R01, R02, G18. After one prompt fix, each failing case ×3: R01 3/3, G18 3/3, R02 1/3 (it leaves out the about 20% although the chunk is retrieved); no full run on that version. Iteration 3 (confirming run, version `agtvrsn_7801m8qq9djbew5s17q6ebqqef2m`, the about 20% also inside "What was Datasphere?"): R02 3/3, then one full run 41/42 (R 14/14, G 8/8, D 6/6, H 4/5, T 7/7, B 2/2), failing only H24. The bar (38/42 or better, G and D at 100%) is met in that single run |

Rollout and rollback: `docs/runbook-rag-rollout.md`.
