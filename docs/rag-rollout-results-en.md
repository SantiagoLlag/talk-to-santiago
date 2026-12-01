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
