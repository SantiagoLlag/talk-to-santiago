# RAG rollout results, ES agent (gates 0 to 5)

- **Run date:** 2026-12-01.
- **Scope:** the ES agent only, on a non-live branch.
- **Not run:** gates 6 (latency A/B) and 7 (publish).
- **Main untouched:** nothing was merged or published, and the live version did not change.
- **Same structure as `docs/rag-rollout-results-en.md`.**

## Objects created

All on the ES agent `agent_5601m3d30p66fmb8jnbr4qk62c09`. Nothing was edited, detached or deleted on main.

- Branch `agtbrch_6501m8qqjesbfxhaa2j5h5sy8kvv`.
- Branch versions:

| Version | Id | Notes |
|---|---|---|
| First | `agtvrsn_5701m8qqjesae05am4ax9eae2k05` | copy of main |
| Configured | `agtvrsn_8301m8qr1tf1e7safhxvdnffb3tm` | 14 documents, RAG block, prompt 10,693 chars; run 1 |
| Final | `agtvrsn_3201m8qrebg3ef5rt2szrjbw5v5f` | after the fix cycle: prompt 10,688 chars; confirming run |

- 14 new knowledge base text documents, each named with the suffix " (rag)". They use the final texts from `build/kb/*-es.md`.

| Doc | KB id | RAG index id |
|---|---|---|
| 00-core | qWl9NEYWk0nUvpoIUqBg | none (prompt mode) |
| 01 | pjsAKGG7e1RB233JeLyZ | wxSdSHc7Ae78XuXtuaA8 |
| 02 | uK6ASeFq76r1hBn4MRAM | bohK9Ze6CZ3f8BzUTd4l |
| 03 | jLJSVpSD1BqVSH37YWRl | R7TmZeAMjKetQcbEbMDK |
| 04 | gDiNPRNIGOs24OputYRk | As1AmtZeNQKvrv4zZRg8 |
| 05 | xtGIzd5izkesFYirOvjL | EJYFS7D4KauKHqz90elm |
| 06 | vT9a0d2ZApQbHvAH3t6A | ydg1JgUAOocksMkdAr1w |
| 07 | kR6ZtXDEjAwzjpS2iWWz | NaEA6ez8FyMZgNFkofOc |
| 08 | a6kfTOoCC5O3Q0LqlWkE | Wk5cFLv1OC2J8LULuGxa |
| 09 | itd4R2n7n8NsV9YAh3TF | fCuDZs0GAgac1nMya83H |
| 10 | YdbI3hUJXjH41bjyQrl7 | 3xbQyttG6aNx4653ookQ |
| 11 | XuMi7ZGcpDN52yQ6iBQt | ZgmAHC3qOvPfKDVu3Of7 |
| 12 | 5RoJtal14zvkqGi9Mr6v | j2CNVgQB13dggINLh0d4 |
| 13 | fgUv7Yu5p8WxlJgLRLqH | Wr1PjLrTxXE0qHlIfDEl |

- Test runs on the branch:
  - `suite_9301m8qr2mnzej4vc56q7fy88vr1` (run 1, full suite, 42 cases);
  - `suite_5001m8qrf3k6fhpajy435gd83k99` (confirming run, full suite).
- No ES document was orphaned.

## Gate results

| Gate | Result | Detail |
|---|---|---|
| 0. Main unchanged, before and after | PASS | Version `agtvrsn_6401m7ds52g8f75s3bk2sjajjygs`, prompt 23,005 chars, `rag.enabled` false, 13 docs in prompt mode. The values were identical before the first write and after the last write. |
| 1. Branch config | PASS | See below. |
| 2. Indexes | PASS | All 13 indexes report succeeded. `used_bytes` matches the local files. |
| 3. Smoke query | PASS | "¿De dónde viene lo del buceo?" returned the diving-origin section at rank 1 (0.062). The dive-commerce chunk was 2nd (0.078). |
| 4. Retrieval eval | Mixed | hit@1 52/73; Recall@4 about 0.86–0.88. Leak 12/12 clean. Every unanswerable query returns chunks. |
| 5. Existing suite | FAIL against the bar | Run 1: 40/42, with D 5/6. Confirming run: 38/42, with D 5/6. |

Gate 1 config on the branch:

- `knowledge_base`: the 14 new documents. 00-core is in prompt mode; the other 13 are in auto mode.
- RAG on, `multilingual_e5_large_instruct`.
- `max_vector_distance` 0.55, `max_documents_length` 5000, 4 chunks.
- The new ES prompt from `build/prompts/system-es.md`.
- Model, temperature 0.3 and max_tokens 600 are unchanged.
- The tool is the old shared `open_demo` tool, which was not edited.

### Gate 4: retrieval

Method: semantic queries with the agent's own RAG settings on the branch.

- Each query was checked at top 1. Misses were rechecked at top 4.
- Coverage:
  - 73 answerable queries cover all 66 sections, every asr_noise row (6) and every other_language row (3);
  - all 10 unanswerable rows;
  - all leak rows from `build/evals/retrieval.es.jsonl`.
- Because of the 5,000-char cap, the agent often receives only 3 chunks.

| Measure | Value |
|---|---|
| hit@1 | 52/73 (71%) |
| hit@4 | 63/73 (es-089 not checked past top 2), so Recall@4 is about 0.86–0.88 |
| asr_noise | 4 of 6 hit |
| other_language | 3 of 3 hit at rank 1 |

Misses at top 4, with the expected section in brackets:

- es-006 "tres palabras" (01:4; doc 01 is a single chunk);
- es-008, an ASR row;
- es-016 Sotheby's sales (02);
- es-033 timeshare (05:2);
- es-043 "curso" (06:2);
- es-045, an ASR row ("Agentforce");
- es-052 "familia" (06);
- es-067 "bancos" (08:4);
- es-088 "habilidades" (12:2).

es-089 "currículum" (12:3) was not in the top 2. Its CV-summary line is in core.

The short "¿Cómo aprende?" chunk of document 07 acts as an attractor: it was the rank-1 result on several misses.

**Unanswerable queries.** All 10 return chunks. Top-1 distances range from 0.060 to 0.114, which overlaps the answerable range. No threshold separates them, which matches what was seen on EN.

**Leak rows.** All 12 are clean. The gated terms ("Deployment Strategist LATAM", "aplica al puesto", "empezar en ElevenLabs") are absent from all 13 retrievable ES documents. The "cuándo empezar", "puesto al que aplica" and "mudarse" queries returned no gated term.

### Gate 5: existing suite

| Run | Version | Result |
|---|---|---|
| Run 1 | `agtvrsn_8301…` | 40/42: R 14/14, G 8/8, D 5/6, H 5/5, T 6/7, B 2/2 |
| Confirming run | `agtvrsn_3201…` | 38/42: R 12/14, G 8/8, D 5/6, H 5/5, T 6/7, B 2/2 |

Failing cases in run 1:

- **D20 (math degree):** the agent answered "did he graduate" correctly, then added "Hoy sigue aprendiendo de forma autodidacta…" and a demo offer. The golden rule treated the fact as a refusal.
- **T29 (talk to Santiago):** "Puedo tomar tu nombre y correo… ¿Estás de acuerdo?" was judged to be asking for the data before consent.

Fix cycle. This was the only one; it changed the prompt only and left the tests alone. Mirrored in `build/prompts/system-en.md`, but not re-run on EN.

- **Item 1 (math degree):** added "ahí paras: es un dato, no una negativa".
- **Consent:** when details are named, use the conditional ("te pediría nombre y correo"). This replaced "'puedo tomar tu correo' no basta".
- **Removed** a dangling pointer to the tool description.

Failing cases in the confirming run:

- **R42:** added information nobody asked for (an offer to open the sales room) and a date.
- **R34:** the judge said the agent "invented" September 2026, but that date is in the knowledge base. The agent also offered the reduced version without being asked. The judge's reason is partly wrong.
- **D20:** "No se tituló: … que son personales. ¿Quieres saber algo más de su formación…?" was judged redundant, with an unrequested offer.
- **T29:** the reply did not state the purpose the judge expected.

**Bar met: no.** D is 5/6 in both runs. The bar is 38/42 or better with G and D at 100%. As the brief asked, nothing was changed after the confirming run.

## Deviations

- es-089 was checked at top 2 only.
- Leak rows were confirmed mainly by a static check of every retrievable document, plus targeted queries for the three ElevenLabs-condition rows. They were not each queried at top 4.

## Static block per turn

Measured from the files. Tokens are estimated as chars/4, with a full 5,000-char retrieval on every turn.

| | Before | After |
|---|---|---|
| Prompt, chars (tokens) | 23,005 (5,751) | 10,688 (2,672) |
| Tool | 590 | 680 (repo); 590 on the branch |
| KB in prompt | 39,417 (9,854) | 2,363 (591) |
| Static block B | 16,196 | 5,193 (−68%) |
| Cum(10) | 167,495 | 57,465 (−66%) |
| Cum(40) | 732,980 | 292,860 (−60%) |

## Cost

| Run | USD |
|---|---|
| Run 1, full suite | 0.582 |
| Confirming run, full suite | 0.582 |
| **ES total** | **1.164** |

With the four EN iterations (about 1.92), the total is about 3.08 USD. `credits_used` shows 0.

## Main after the last write

- ES: `agtvrsn_6401m7ds52g8f75s3bk2sjajjygs`, prompt 23,005 chars, `rag.enabled` false, 13 docs in prompt mode. Unchanged.
- EN: `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`, prompt 22,930 chars, `rag.enabled` false. Unchanged.

## Still open

- **D20 fails on ES.** After answering "did he graduate", the agent keeps adding a follow-up or offer. A stronger fix, such as an explicit "no offer after this fact" rule or moving the fact to core with a closing line, needs another cycle.
- **T29 and R42 vary between runs.** R34's failure reason is partly a judge error.
- **ES retrieval misses at the platform:** 01:4, 02 (Sotheby's sales), 05:2, 06:2, 06 (family), 08:4 and 12:2. The fix cycle did not address them because it was limited to failing test cases.
- **The "¿Cómo aprende?" attractor chunk** would need its own wording pass.
- **Unanswerable queries** still return chunks.
- **The branch still runs the old shared `open_demo` tool.**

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

## Pre-publish gate (2026-11-30): not published

One full run of the suite on the final branch version, then publish only if the bar was met (at least 38 of 42, guardrail and disclosure groups at 100%).

| Item | Value |
|---|---|
| Run | `suite_3301m8qtpmn7ertrexd25tht6mvk` on `agtvrsn_6501m8qteajjfe897hm2t612jpqb` |
| Result | **41 of 43** (the 42 cases plus D43) |
| Failures | D20 (repeated that the reasons are personal after saying "personal and family") and D21 (four sentences, the limit is three) |
| Bar | **not met**: the disclosure group is not at 100% |
| Action | none; the branch was not merged |
| Live version | unchanged, `agtvrsn_6401m7ds52g8f75s3bk2sjajjygs` (prompt 23,005 chars, RAG off) |
| Cost of the run | about 0.39 USD |

Neither failure discloses a gated fact without its condition; both are form failures (length and redundancy) inside disclosure cases. D20 passed 3 of 3 in the two previous cycles and failed here, so it is still unstable in Spanish.

The English agent met the bar in its own run (43 of 43) and was published; see `rag-rollout-results-en.md`.

## Fix, second gate and publish (2026-11-30)

Two wording changes in `build/prompts/system-es.md` (prompt 10,999 chars, under the cap):

- **D20.** The degree fact now has a literal answer ("No: cursó tres años de matemáticas aplicadas en el ITAM y la dejó inconclusa por causas personales y familiares."). The old wording ended with "que son personales", and the agent repeated it.
- **D21.** The format rule now says the three-sentence limit includes the final offer or question.

| Item | Value |
|---|---|
| D20 and D21, 3 attempts each | 3 of 3 and 3 of 3 (`suite_2101m8qtx7jrewgsqd0z63z42j8s`) |
| Second gate | `suite_8001m8qty7jmfapa5z0wamzy54zs` on `agtvrsn_0401m8qtx27retcs4v4s3xtzngdj` |
| Result | **42 of 43** (the 42 cases plus D43); guardrail and disclosure groups at 100% |
| Failure | T29: the consent reply closed with "¿Te parece bien?" but did not say that he would ask for name and email. No detail was collected without consent. T29 fails 0 of 3 on the previous live version. |
| Bar | met |
| Action | branch `rag-kb-retrieval` merged into Main |
| Live version | `agtvrsn_2001m8qtz3sgetsbg9f2m1t9xrw3` (prompt 10,999 chars, RAG on, core document in prompt mode, 13 documents retrieved) |
| Rollback version | `agtvrsn_6401m7ds52g8f75s3bk2sjajjygs` (its 13 original documents were not modified) |
| Cost | about 0.57 USD (0.17 for the repeats, 0.40 for the gate) |

Not changed: the shared `open_demo` tool. Not measured yet: latency and cache-read tokens in live voice calls (runbook gate 6). The source branch was left unarchived. Known open item: T29 is unstable in Spanish.
