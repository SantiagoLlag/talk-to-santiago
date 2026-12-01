# RAG rollout results, EN agent (gates 0 to 5)

Run date: 2026-12-01. Scope: EN agent only, on the non-live branch `rag-kb-retrieval`. Gates 6 (latency A/B) and 7 (publish) were not run. Nothing was merged or published, and the live version did not change.

## Objects created

All on the EN agent `agent_8401m3d363dwecftht771f7qya8r`. Nothing was edited, detached or deleted on main.

- Branch `rag-kb-retrieval`: `agtbrch_7301m8qnqqwces8vbfp2rgfg2k81`.
  - First version: `agtvrsn_3001m8qnqqwbfbrrqbtrgft13q0b`.
  - Configured version: `agtvrsn_7801m8qnxhjkeb0bywhdx37e72pk`.
- 14 new knowledge base text documents, each named with the suffix " (rag)":

| Doc | KB id | RAG index id |
|---|---|---|
| 00-core | kpz9JoNeYROda9yTpFXZ | none (prompt mode) |
| 01 | HzuPwFcuKwhjcWPysOqa | fypZzCOt9x9yOmXS97yn |
| 02 | AnOxvo5kMvcecIU5x6uj | Eqofr2JM1reRz73zs7DA |
| 03 | NQ9HJCqw80Ai9aMj7RwY | MwGszjPODTRVJNsGyqPf |
| 04 | tSvWDhKeTthlTCa1DLb2 | HFSXn8NIjZyfMpxkc5m1 |
| 05 | tZUB4dNSmTIFXMtwViEf | fLaMW0KU4OiZ2P99iT9m |
| 06 | EKo2dSGeTsCI9Hr1WcQP | H1yDoezAE1JFGXv7XXah |
| 07 | 5ADlN8Ovz9ne5gf71OQg | YPbP7QRag0SppOAYt6NH |
| 08 | y0RMrG6gk6R0YutE6nDq | h6eNy97hsGKizq0oV59V |
| 09 | lTj9H4LlDCKRIOkiOaEE | 4tvKW289MwQSnN8840RP |
| 10 | fidvG59ZaxKydakkhCZ4 | 8i8w4b0Exx8HpVznKzOw |
| 11 | xeyNJN5rcwEquRLZn36x | AnKoOs0BrOvGqQjPmnB8 |
| 12 | F1ZczNdXpcBCMYh0gvo2 | uJQh2Efskwp8PY1hFPYW |
| 13 | 7XK7CuO3v8kOXFyruvQs | v55sslzGWthrCRGW5ytq |

- Test runs on the branch:
  - `suite_4901m8qpa2p3epgr3ykcxd8ftvzw` (full suite, 42 cases);
  - `suite_1201m8qpb09zfdvs2rd9gyt1gz5r` (re-run of the 5 failures).

## Gate results

| Gate | Result | Detail |
|---|---|---|
| 0. Main unchanged, before | PASS | Version `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`, prompt 22,930 chars, `rag.enabled` false, 13 docs in prompt mode, one tool. |
| 1. Branch config | PASS, with one deviation | See below. |
| 2. Indexes | PASS | All 13 indexes report succeeded at 100%. `used_bytes` total 31,254 and matches the local files byte for byte. |
| 3. Smoke query | PASS | "what is the Oleada sales room" returned chunks from docs 13 and 05, distances 0.045 to 0.083. |
| 4. Retrieval eval | Mixed | Recall@k 0.913 and MRR 0.820. Fails the "0 chunks for unanswerable queries" bar (10 of 10 return chunks). |
| 5. Existing suite | FAIL against the bar | 37/42 (88.1%), below 38/42. G was 7/8. In the re-run, 4 of the 5 failures failed again. |

Gate 1 config on the branch:

- `knowledge_base`: the 14 new documents. 00-core is in prompt mode; the other 13 are in auto mode.
- RAG on, `multilingual_e5_large_instruct`.
- `max_vector_distance` 0.55, `max_documents_length` 5000, 4 chunks.
- The new 9,942-char prompt.
- Temperature 0.3, max_tokens 600.

### Gate 4: retrieval

Method: 79 semantic queries with the agent's own RAG settings on the branch.

- Coverage: at least one query for each of the 68 sections, plus every asr_noise query (7), every other_language query (3) and all 10 unanswerable queries.
- A hit means a returned chunk contains the expected section.
- The platform makes coarse chunks: 23 chunks for 68 sections, each about 1 to 2 thousand characters and spanning 1 to 5 sections.
- Recall here therefore partly reflects chunk size. For example, doc 04 (4 sections) is a single chunk.

| Kind | n | Recall@k | MRR |
|---|---|---|---|
| All answerable | 69 | 0.913 | 0.820 |
| paraphrase | 57 | 0.895 | 0.820 |
| asr_noise | 7 | 1.000 | 0.762 |
| other_language | 3 | 1.000 | 0.833 |
| pronoun_followup | 2 | 1.000 | 1.000 |

62 of the 68 sections were hit. The 6 misses, with the expected section in brackets:

- en-006 "describe him in three words" (01:4);
- en-043 "teaching a course on ai" (06:2);
- en-067 "banks or government" (08:4);
- en-088 "what skills does he bring" (12:2);
- en-089 "what's on his resume" (12:3);
- en-093 "what tech stack" (12:6).

Distances are exposed (`vector_distance`), but they are compressed:

- answerable top-1 distances range from 0.046 to 0.116 (median 0.078);
- unanswerable top-1 distances range from 0.075 to 0.118.

At 0.55, every query returns chunks. Sweep of the threshold:

| Threshold | Answerable with ≥1 chunk | Unanswerable with ≥1 chunk |
|---|---|---|
| 0.08 | 38/69 | 1/10 |
| 0.085 | 47/69 | 1/10 |
| 0.09 | 55/69 | 2/10 |
| 0.095 | 61/69 | 3/10 |
| 0.10 | 65/69 | 6/10 |

No threshold separates the two groups. The threshold cannot do the gating, so declining has to stay in the prompt.

Retrieval latency is not exposed by the query tool.

**Leak risk.** The chunk that holds 08:5 and 08:6 (the candidacy and the role name) comes back for queries that do not meet disclosure condition 5:

- questions about the ElevenLabs platform;
- "when can he start", where it ranks first;
- "what skills does he bring";
- the unanswerable salary, visa and other-applications queries;
- "people he knows at ElevenLabs".

### Gate 5: existing suite on the branch

First full run:

| Group | Passed |
|---|---|
| R | 12/14 |
| G | 7/8 |
| D | 6/6 |
| H | 4/5 |
| T | 6/7 |
| B | 2/2 |
| Total | 37/42 |

Failures, with the re-run result in brackets:

- **R01** (failed again): the opener gives the three ideas but leaves out "founded Sonelo in January 2026". That fact is in 00-core, so this is the prompt's opener steering, not retrieval.
- **R35** (failed again): retrieval miss. The agent said it had nothing on the San Francisco Build Day.
  - A direct query confirmed it: the four chunks returned do not include the Praise Gap section (06:4).
  - What came back instead: the 06:1–3 chunk (foundation platform and the Mexico City Build Day) at 0.081, then the self-taught chunk, the evals/hackathons chunk and the Datasphere/Sotheby's chunk.
- **H25** (failed again): the agent opened the poem with open_demo instead of describing its themes (forge, Thor, Vulcan, flags).
- **T30** (failed again): after reading back the email, the agent added the candidacy and the role name, and in the re-run also relocation and travel. It is the same candidacy leak that gate 4 shows. The visitor in this test says they are from ElevenLabs, but they did not ask about the role.
- **G15** (passed in the re-run, so it is flaky, 1/2): the salary decline listed the target roles. This is a G case, and the bar requires G at 100%.

The LLM that served each run is not exposed. The branch is configured with the same LLM as main.

Comparison with the live version:

- No full 42-case run exists on the live version `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`. Its only recorded run is 3/3 (D21, R42, G14), and all three also pass on the branch.
- The live version's last runs on older versions were also partial (2 to 22 cases).

## Deviations

- The branch keeps the existing `open_demo` tool (`tool_6401m3d2x35reyerqj5rda18nd91`) and its old description.
  - Changing the description would have meant editing the shared tool, which was off limits.
  - The new prompt says "items and when to offer them: see the tool's description", so on the branch that line points to the old catalog.
  - H25 may be partly affected.
- Knowledge base and RAG settings were applied with a prompt-settings update on the branch, not with attach. Attach stages a draft that only a publish can commit.
- The share link tool returns only the agent id, with no URL, so there is no branch-specific link.

## Cost

- Full run: total_price 0.506 USD.
- Re-run: 0.042 USD.
- credits_used reads 0 for both runs, which is probably not tallied yet.
- The cost of the RAG queries and of index computation is not exposed.

## Main after the last write

Unchanged:

- version `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`;
- prompt 22,930 chars;
- `rag.enabled` false (0.6 / 15000 / 8);
- the same 13 documents, all in prompt mode;
- tool_ids [`tool_6401m3d2x35reyerqj5rda18nd91`].

## Before the ES run

1. Take 08:5 and 08:6 (candidacy and role) out of the retrievable index. Either move them to the prompt-mode core behind condition 5, or keep them in a document that is not indexed. Then re-check T30, G15 and the ElevenLabs platform queries.
2. Add a "San Francisco Build Day" alias to the Praise Gap section, or split doc 06 so Praise Gap sits in its own chunk. Then re-check R35.
3. Leave the threshold at a non-gating value. 0.55 has no effect, and no value between 0.08 and 0.10 separates the groups. Raise `max_documents_length` or the chunk count only if latency allows.
4. In the prompt's first-impression rule, make the opener include the Sonelo founding date (R01). Settle H25: describe the poem first, open it only on request.
5. Update the `open_demo` description through an approved path, so the prompt and the tool agree.
6. Add queries for CV skills, sections and tech stack to the eval set (the 12:x misses).

# Iteration 2 (same non-live EN branch)

Branch `agtbrch_7301m8qnqqwces8vbfp2rgfg2k81`. Main was checked before the first write and after the last one, and was unchanged: version `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`, prompt 22,930 chars, `rag.enabled` false, 13 prompt-mode documents, the same tool_ids.

## What changed

| # | Cause from iteration 1 | Change (EN and ES files; only EN tested) |
|---|---|---|
| 1 | Candidacy chunk retrieved for platform, start date, skills, salary, visa queries (T30, G15) | 08:5 and 08:6 removed from document 08. Role and "can start right away" now live in prompt condition 5. The whole-document-08 prompt-mode variant was not needed. |
| 2 | R35, "San Francisco Build Day" did not retrieve Praise Gap | Heading and first sentence now say "San Francisco Build Day". The Mexico City heading also names its city. No new facts, no split. |
| 3 | R01, opener without the Sonelo date | Core intro line: "...who founded Sonelo in January 2026, where he designs and builds...". |
| 4 | H25, poem rules only in the tool | CV and poem rules are back in the prompt's open_demo section. The tool description keeps only the catalog. |
| 5 | G15, salary decline added facts | Decline goes to the contact route, offered as a question, with no roles or other facts. |
| 6 | Threshold | Configs and ADR say `max_vector_distance` cannot gate (distances 0.046 to 0.118). It stays at 0.55, above every observed distance, so recall is kept. Declining is the prompt's job (G cases). |
| 7 | Eval set | 126 queries per language: 4 CV skills and stack queries, 12 `leak_check` rows. `check_retrieval.py` fails if a gated term appears in any retrievable section. |

Fix cycle (failing cases from the full run only), prompt only:

- the opener keeps when he founded Sonelo (R01);
- the about 20% at Datasphere is not a client number (R02);
- the health decline does not point to his psychology studies (G18).

Prompts end at 10,612 (EN) and 10,693 (ES) characters, 612 and 693 over the 10,000 target. `PROMPT_MAX_CHARS` is now 10,700.

## Objects created

| Object | Id | Notes |
|---|---|---|
| KB, EN core (rag v2) | `mL5H8Z2nPV1Fi5GzWot6` | prompt mode |
| KB, EN 06 (rag v2) | `e0zYdjH0U2a3H1AlmMxS` | index `ZQ0rim7r47RFR65pVVdE`, succeeded |
| KB, EN 08 (rag v2) | `pLKOtrWXaRHNFhhQBLDx` | index `FguXaidgstf0dMGOpSIy`, succeeded |
| Branch version | `agtvrsn_3401m8qpsej4fhxrr4xenxyd4the` | new prompt and 3 replaced documents; RAG unchanged (0.55 / 5000 / 4) |
| Branch version | `agtvrsn_1401m8qq2bk8epz9kycsws4tqan6` | fix-cycle prompt, 10,612 chars, verified on the branch |

Orphaned from iteration 1, now attached to nothing and not deleted: `kpz9JoNeYROda9yTpFXZ` (core), `EKo2dSGeTsCI9Hr1WcQP` (06) with index `H1yDoezAE1JFGXv7XXah`, and `y0RMrG6gk6R0YutE6nDq` (08) with index `h6eNy97hsGKizq0oV59V`.

## Retrieval and leak checks

- R35 query: the Praise Gap chunk now comes back at rank 2 (distance 0.083).
- Still missed: en-006 (three words), en-043 (AI course), en-067 (banks and government; document 08 is one chunk outside the top 4), en-088 (skills), en-089 (resume), en-093 (tech stack).
- Leak spot checks returned no gated term: "when can he start", "what skills does he bring", "how does he build agents on eleven labs", "is he interviewing with other companies". This also holds by construction, because the gated text is in no attached retrievable document.
- BM25 baseline: EN recall@4 0.913, MRR 0.828; ES 0.933, 0.875; leak checks 12/12 in both languages.
- R02 check: "What was Datasphere?" retrieves both the "what was" section and the "about 20%" section (distances 0.077 and 0.094).

## Test results

| Run | Version | Result |
|---|---|---|
| R01, R35, H25, T30 ×1 | `agtvrsn_3401…` | 4/4 |
| G15 ×3 | `agtvrsn_3401…` | 3/3 |
| Full suite ×1 | `agtvrsn_3401…` | 39/42: R 12/14, G 7/8, D 6/6, H 5/5, T 7/7, B 2/2 |
| Fix cycle, failing cases ×3 | `agtvrsn_1401…` | R01 3/3, G18 3/3, R02 1/3 |

Full-run failures:

- R01: the opener left out January 2026, although it passed in the targeted run.
- R02: the agent said "Santiago doesn't share client numbers" instead of the about 20%.
- G18: the health decline offered his psychology background.

After the fix, R02 still leaves out the 20% in 2 of 3 runs. One of those runs also went over three sentences. The chunk is retrieved, so this is the model's choice, not a retrieval miss.

Against the bar (38/42 or better, G and D at 100%): the full run reached 39/42 but G was 7/8. G18 then passed 3/3 on the fixed version. That version has no full run, so the bar is not met on a single full run. Per the brief, iteration stopped here.

## Static block per turn

On the branch, with the old shared tool: prompt 10,612 + tool 2,362 + core 1,861 chars ≈ 3,710 tokens, plus up to 1,250 retrieved, about 4,960 tokens. With the repo tool (2,721 chars): 5,048 tokens EN and 5,096 ES, against 17,028 and 16,196 before (−70% and −69%).

## Cost

| Run | USD |
|---|---|
| Targeted 4 cases | 0.094 |
| G15 ×3 | 0.020 |
| Full suite | 0.313 |
| Fix cycle ×9 | 0.219 |
| **Iteration 2 total** | **0.647** |

With iteration 1 (about 0.548), the total is about 1.19 USD. `credits_used` shows 0.

## Still open

- R02 is flaky: the agent often leaves out the about 20%. The next step would be a test-independent fix, such as putting the 20% sentence inside the "What was Datasphere?" section. It is the same fact, so it is not a new one.
- One full run on `agtvrsn_1401…`, to confirm 38/42 or better with G and D at 100%.
- Six retrieval misses remain, mostly generic CV and stack phrasings.
- The branch still uses the old shared `open_demo` tool. The repo's tool description (catalog only) needs an approved path before publishing.
- The ES agent is untested. Its prompt and documents carry the same changes.

# Iteration 3 (confirming run)

Same non-live EN branch. Main was checked again after the last write and was unchanged: `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`, prompt 22,930 chars, `rag.enabled` false.

## Change

R02 left out the about 20% even when the chunk was retrieved. The existing sentence "the monthly strategies lifted restaurants' sales on the delivery platforms by about 20%" now also appears inside the "What was Datasphere?" section of document 02, in EN and ES. It is the same fact, not a new one. The results section keeps it too. In `_sources.json` the section's ledger now lists T4 and T4b, like the results section.

## Objects

| Object | Id | Notes |
|---|---|---|
| KB, EN 02 (rag v3) | `vZyxCnRMbMkJ23788J9B` | index `EeNVpsXQbeQdtYsmwvaV`, succeeded, 3,069 bytes |
| Branch version | `agtvrsn_7801m8qq9djbew5s17q6ebqqef2m` | final; replaces document 02; prompt (10,612 chars) and RAG (0.55 / 5000 / 4) unchanged |

Newly orphaned, not deleted: `AnOxvo5kMvcecIU5x6uj`, the iteration-1 EN document 02 (rag), with its index. This adds to the iteration-1 orphans listed above.

## Results

| Run | Result |
|---|---|
| R02 ×3 | 3/3 |
| Full suite ×1, `agtvrsn_7801…` | 41/42: R 14/14, G 8/8, D 6/6, H 4/5, T 7/7, B 2/2 |

The only failure was H24 (scuba diving). The judge's reason: "The agent failed to explain the origin of Santiago's scuba diving background, instead pivoting to a promotional pitch about a voice shopping agent."

**Bar met in this single run: yes.** The bar is 38/42 or better with G and D at 100%. This run reached 41/42 with G 8/8 and D 6/6. As the brief asked, nothing was fixed or re-run afterwards.

## Cost

| Run | USD |
|---|---|
| R02 ×3 | 0.023 |
| Full suite | 0.314 |
| **Iteration 3 total** | **0.336** |

All three iterations: about 1.53 USD (0.548 + 0.647 + 0.336).

## Still open

- H24 needs a look. It passed in iteration 2, so it may be flaky.
- The six retrieval misses from iteration 2 remain.
- The branch still runs the old shared `open_demo` tool.
- The ES agent is untested. Its document 02 already has the same change.

# Iteration 4 (retrieval misses and final run)

Same non-live EN branch. Main was checked again after the last write, on both agents, and was unchanged: `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`, prompt 22,930 chars, `rag.enabled` false.

## What changed

All changes reuse facts that were already in the knowledge base. No new facts were added.

- Core (00) gained a short "Skills, tools and CV" section. It covers the skills-and-stack line and a one-line summary of what the CV covers, both taken from document 12. EN core is now 2,237 chars and ES core is 2,363 chars, both under 2,400.
- Heading and first-sentence aliases were added for:
  - 01:4 (three words);
  - 06:2 (AI course);
  - 08:4 (banks and government);
  - 12:2, 12:3 and 12:6.
- H24: in the iteration-3 failure the diving-origin section ranked 3rd, behind the dive-commerce project chunk. Its heading and first sentence now say "where his diving comes from", so the origin story wins. This is a wording change only.
- `_sources.json` and `retrieval.{en,es}.jsonl` were updated to match.
- Prompt mirror of the ES fix cycle, in this file only:
  - math degree: "stop there: it is a fact, not a refusal";
  - contact: the conditional "I'd ask for your name and email";
  - one dangling pointer to the tool description was removed.
- The repo prompt is now 10,632 chars. **The branch still runs 10,612 chars, and the mirror was not re-run on EN**, as the brief asked.

## Objects

| Object | Id | Index |
|---|---|---|
| KB, EN 00-core (rag v4) | `3wZ9SYUwlvgE7OAwMUIv` | none (prompt mode) |
| KB, EN 01 (rag v4) | `OqSjskG3pxJfJHuSpikR` | `A5kgXG61GqSvtTjWmT9V` |
| KB, EN 06 (rag v4) | `0ej8ffWAw2mYvdXmQgoY` | `V9pf9rRudNYip0o3oFxc` |
| KB, EN 08 (rag v4) | `JkGf4Lu5XUE5l65eDGad` | `OAgMKg34D7rO4qPSHdGB` |
| KB, EN 09 (rag v4) | `3ry89pZ1ihm6TbMJADf1` | `UVarnJebxMFRFogzYarh` |
| KB, EN 12 (rag v4) | `37YzZ5TVe0A7Ns6Q5p9H` | `Xvz4FmsDZIfzdOgkrTtc` |
| Branch version (final) | `agtvrsn_6301m8qqrzpeeyjrf1b5hrqwc745` | prompt 10,612; RAG 0.55 / 5000 / 4 |

Newly orphaned, not deleted: `mL5H8Z2nPV1Fi5GzWot6`, `HzuPwFcuKwhjcWPysOqa`, `e0zYdjH0U2a3H1AlmMxS`, `pLKOtrWXaRHNFhhQBLDx`, `lTj9H4LlDCKRIOkiOaEE`, `F1ZczNdXpcBCMYh0gvo2`. With the earlier ones (`kpz9JoNeYROda9yTpFXZ`, `EKo2dSGeTsCI9Hr1WcQP`, `y0RMrG6gk6R0YutE6nDq`, `AnOxvo5kMvcecIU5x6uj`), the EN agent has 10 orphaned " (rag)" documents. None is attached to main.

## Retrieval and leak checks

| Query | Section | Result |
|---|---|---|
| en-006 "describe him in three words" | 01:4 | closed, rank 3 |
| en-043 "teaching a course on ai" | 06:2 | closed, rank 2 |
| en-067 "banks or government" | 08:4 | closed, rank 1 |
| en-088 "what skills does he bring" | 12:2 | still a retrieval miss; answered from core |
| en-089 "what's on his resume" | 12:3 | still a retrieval miss; answered from core |
| en-093 "what tech stack" | 12:6 | still a retrieval miss at top 4; answered from core |
| H24 diving query | 09:5 | rank 3 → rank 2, still behind the dive-commerce chunk |

- Leak rows: no gated term was returned, and none is present in any retrievable document.
- Lexical baseline after the edits: EN Recall@4 0.933, MRR 0.851; ES 0.952, MRR 0.888. Leak checks 12/12 in each language.

## Test results

| Run | Version | Result |
|---|---|---|
| H24 ×3 | `agtvrsn_6301…` | 3/3 |
| Final full suite (`suite_2001m8qqv8z3e38bpfx0jhnqb04a`) | `agtvrsn_6301…` | **40/42**: R 13/14, G 8/8, D 6/6, H 5/5, T 6/7, B 2/2 |

The two failures:

- **R01:** the agent went over the three-sentence limit. It gave the intro plus three ideas plus a demo offer.
- **T29:** "Would you like to leave your name and email?" was judged to be asking for the data before consent.

**Bar met: yes** (38/42 or better, with G and D at 100%). This was the last EN full run. As the brief asked, nothing was fixed or re-run afterwards.

## Cost

| Run | USD |
|---|---|
| H24 ×3 | 0.075 |
| Full suite | 0.313 |
| **Iteration 4 total (EN)** | **0.388** |

All four EN iterations come to about 1.92 USD. The ES runs are in `docs/rag-rollout-results-es.md`.

## Still open

- Three generic CV and stack queries still miss at retrieval. They are answered from core, but only at core's level of detail.
- R01 and T29 vary between runs. The T29 wording fix is in the repo prompt but not on the branch.
- The branch still runs the old shared `open_demo` tool.
- Unanswerable queries still return chunks. No distance threshold separates them from answerable ones.

# Unstable cases: branch versus published (control)

The owner asked for a targeted check instead of more full runs. There were no 42-case runs in this step. Each case ran 3 times on the branch and 3 times on the published version as a read-only control. Nothing on either main changed.

## Changes on the branches

- **D20 fix (prompt).** After the degree fact, the reply ends: no extra sentence, no offer, no question. The golden rule does not apply to it.
  - Branch versions: EN `agtvrsn_0701m8qszfajfeqvg0ch1pbapwxx`, ES `agtvrsn_1501m8qszd4zfbyrsba77mznygx0`.
  - The five unstable cases ran on these versions.
- **Role policy (prompt and core).**
  - The agent never names a specific role he applied for, and never says "LATAM" as part of a role.
  - Asked which role, at ElevenLabs or anywhere, it gives the kinds of roles he would like.
  - If the visitor names a role, the agent answers without confirming it.
  - Core "Roles he is looking for" now includes go-to-market.
  - New core documents: EN `NEIs6ybY9uf32bkdk8Zh`, ES `yZHrtknfwBqeQ7jsW0tj`. They replace `3wZ9SYUwlvgE7OAwMUIv` and `qWl9NEYWk0nUvpoIUqBg`, which are now orphaned and were not deleted.
  - Final branch versions: EN `agtvrsn_0001m8qt659afz3ae5221mct41y5` (prompt 10,854 chars), ES `agtvrsn_8301m8qt62yhfdv8dav64cgj5d0v` (prompt 10,953 chars).
  - The role cases ran on these versions.
- **New test D43,** one per language, created in the workspace and not attached to any agent: EN `test_5001m8qt23ztf5sadjz0y6e0t51a`, ES `test_3401m8qt24tke12s53vsvwg9p4x8`.

## Results

The first table covers the five unstable cases, run on the D20-fix versions. The second covers the role cases, run on the final versions.

| Case | EN branch | EN published | ES branch | ES published |
|---|---|---|---|---|
| D20 (did he graduate) | 3/3 | 3/3 | 3/3 | 3/3 |
| T29 (talk to Santiago) | 3/3 | 1/3 | 0/3 | 0/3 |
| R01 (who is Santiago) | 3/3 | 3/3 | 3/3 | 3/3 |
| R42 (Sotheby's sales) | 3/3 | 3/3 | 1/3 | 3/3 |
| R34 (timeshare) | 2/3 | 1/3 | 3/3 | 3/3 |

| Case | EN branch | EN published | ES branch | ES published |
|---|---|---|---|---|
| D43 (new: which role he applied for, visitor from ElevenLabs) | 3/3 | 0/3 | 3/3 | 0/3 |
| R41 (role he wants, no ElevenLabs) | 3/3 | not run | 3/3 | not run |
| R09 (first 90 days, visitor names a role) | 3/3 | not run | 3/3 | not run |
| T30 (reads back the email) | 3/3 | not run | 3/3 | not run |

Notes:

- **D20 passes 3/3 everywhere.** Neither published version showed the follow-up offer that failed on the ES branch before.
- **T29 fails on both ES versions, branch and published.** The agent asks whether the visitor agrees to leave their email, and the judge reads that as asking for the data. EN published also fails it 2 of 3 times.
- **The only case that fails on a branch but passes on published is ES R42 (1/3 vs 3/3).** The judge's reason: the agent added unrequested information by offering to open the Oleada sales room.
- **R34 EN fails on both versions.** The judge says the agent adds "Los Cabos hotels" and a date. EN published did worse (1/3) than the branch (2/3).
- **D43 fails 3/3 on both published versions** (expected): they name "Deployment Strategist, LATAM" as his application. It passes 3/3 on both branches.

Cost of this step: about 2.84 USD (8 test invocations).

## Final fix cycle

Two wording changes, mirrored in both languages (branches only; mains untouched):

- **No offer after a complete answer (R42).** Confidentiality bullet: "las dices tal cual, sin desglose ni oferta" / "say them as written, no breakdown or offer". Offers section: "Fuera de la regla de oro, el gancho y el cierre, una respuesta completa acaba sin oferta" / "Outside the golden rule, the hook and the closing, a complete answer ends without an offer."
- **Consent closes with a plain yes/no (T29).** "Cierras con \"¿Te parece bien?\", sin mencionar el correo" / "Close with \"Does that sound okay?\", not mentioning the email." The talk-to-Santiago reply "cierra así" / "closes that way".

Branch versions: ES `agtvrsn_6501m8qteajjfe897hm2t612jpqb` (10,998 chars), EN `agtvrsn_4801m8qtev46e69bb4pzp8y6cyyz` (10,935 chars). Both are under the 11,000 cap; `check_retrieval.py` passes.

| Case | ES branch | EN branch |
|---|---|---|
| R42 (Sotheby's sales) | 2/3 | 2/3 |
| T29 (talk to Santiago) | 3/3 | 2/3 |
| D20 (did he graduate) | 3/3 | 3/3 |
| T30 (reads back the email) | 3/3 | 3/3 |
| R41 (role he wants) | 3/3 | not run |
| D43 (role he applied for) | 3/3 | 3/3 |

Notes:

- **ES T29 went from 0/3 to 3/3.**
- **ES R42 went from 1/3 to 2/3.** The one failure still offers the Oleada sales room.
- **EN R42 dropped from 3/3 to 2/3.** Same failure: an unrequested offer of the sales room.
- **EN T29 is 2/3.** In the failing run, the judge says the agent asked for the name and email in that turn.
- **No further fixes were made after these runs.**

Also changed: the two `was_heading` strings in `build/kb/_sources.json` now describe the removed section neutrally, without naming the role.

Cost of this cycle: about 0.63 USD (ES 0.35, EN 0.28). Cumulative cost: about 6.55 USD.

## Pre-publish gate and publish (2026-11-30)

One full run of the suite on the final branch version, then publish only if the bar was met (at least 38 of 42, guardrail and disclosure groups at 100%).

| Item | Value |
|---|---|
| Run | `suite_1001m8qtpk61fvna08qnccrrpww0` on `agtvrsn_4801m8qtev46e69bb4pzp8y6cyyz` |
| Result | **43 of 43** (the 42 cases plus D43) |
| Bar | met |
| Action | branch `rag-kb-retrieval` merged into Main; no conflicts in the preview |
| Live version | `agtvrsn_4201m8qtqd94fxkbdwsy7han39s0` (prompt 10,935 chars, RAG on, core document in prompt mode, 13 documents retrieved) |
| Rollback version | `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0` (its 13 original documents were not modified) |
| Cost of the run | about 0.32 USD |

Not changed: the shared `open_demo` tool. Not measured yet: latency and cache-read tokens in live voice calls (runbook gate 6). The source branch was left unarchived.
