# Runbook: rolling out KB retrieval (RAG)

This runbook goes with `docs/adr/0001-kb-retrieval.md`. Run it once per agent (EN, then ES). The agent ids, current version ids and KB document ids are in `build/agent.json`.

Rules:

- Never change the live version first. Every step before step 7 runs on a non-live branch of the agent, or on a duplicate.
- Do not publish until every gate below has passed. A failed gate stops the rollout.

The operation names are the ElevenLabs MCP tool names. Where the exact parameters or behavior are not confirmed, the step is marked **(uncertain)**. Check the tool schema, or do that step in the ElevenLabs dashboard.

## 0. Prepare

1. Run `python3 build/evals/check_retrieval.py` locally. It must print `validation: OK` and exit 0.
2. Write down the current state from `build/agent.json`, for rollback:

   | Agent | Current version | Previous version |
   |---|---|---|
   | ES | `agtvrsn_6401m7ds52g8f75s3bk2sjajjygs` | `agtvrsn_1801m78sw001e9psc0y6x71t44sn` |
   | EN | `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0` | `agtvrsn_1201m78sw4v7e1tvamy25g4spdzy` |

3. Create a working branch with `agents_create_branch` from the current version. If branches are not usable for this agent, use `agents_duplicate` to make a non-live copy (uncertain whether it carries the KB attachments and tests along with it). Check it with `agents_get_branch` / `agents_list_branches`.

## 1. Upload or replace the documents

Upload only the files listed in `knowledge_base` of `build/config/agent.config.{lang}.json`. Do not upload `build/kb/_sources.json`.

- **`00-core-{lang}.md` (new).** Create it with `agents_create_kb_text`, using the `name` given in the config.
- **`01` to `13` (existing).** Choose one of two paths:
  - **Recommended:** create new documents with `agents_create_kb_text`, so that the live version keeps reading the old text until publish.
  - **Not recommended:** replace the text of the existing ids with `agents_update_kb_document`. KB documents are shared across versions (uncertain), so this would change what the live agent reads before publish.
- **Attach to the branch.** Use `agents_attach_kb_document` with `usage_mode: prompt` for 00-core and `usage_mode: auto` for 01 to 13. Detach the old documents from the branch with `agents_detach_kb_document`. Whether attach/detach can target a branch rather than the main version is uncertain.
- **Record the ids.** Put the new ids in `build/agent.json` under `kb` and `agents.{lang}.kb`, together with the new 00-core entry.

Gate 1: `agents_get` on the branch lists exactly the 14 documents, with usage modes matching the config. `agents_get_knowledge_size` shows the prompt-mode part at no more than about 2,400 characters.

## 2. Compute the index per document and wait until it is ready

1. For each `auto` document (13 per language), call `agents_compute_kb_rag_index` with model `multilingual_e5_large_instruct`.
2. Poll `agents_get_kb_rag_indexes` for each document until its status reports success (the exact status string is uncertain). Do not go on while any document is pending or failed.

The earlier attempt returned 0 chunks because this step was never done (`index: []`).

Gate 2: all 13 documents have a ready index for `multilingual_e5_large_instruct`.

## 3. Turn on RAG on the branch and run a smoke query

1. Apply the `rag` block from `build/config/agent.config.{lang}.json` to the branch:
   - enabled;
   - `multilingual_e5_large_instruct`;
   - `max_vector_distance` 0.55;
   - `max_documents_length` 5000;
   - `max_retrieved_rag_chunks_count` 4.

   Use `agents_update_prompt_settings`, or whichever update tool carries `prompt.rag` (uncertain which).
2. Apply the new system prompt (`build/prompts/system-{lang}.md`) and the new `open_demo` tool description in the same way. Use `agents_update_tool` if the tool is a workspace tool, which is shared by EN and ES (uncertain). If it is shared, updating it changes the live agents too. In that case, defer the tool update to step 7, or create a new tool for the branch.
3. Smoke query. Use `agents_query_knowledge_base_rag` (uncertain whether it accepts a branch or version, or only document ids) with one obvious query:
   - EN: "what is the Oleada sales room";
   - ES: "qué es la sala de ventas de Oleada".

Gate 3: the smoke query returns at least 1 chunk, and that chunk comes from document 13.

## 4. Run the retrieval set against the platform index

Run every query in `build/evals/retrieval.{lang}.jsonl` through the same retrieval call as in step 3:

- For `pronoun_followup` rows, prepend `context`.
- Record the returned chunks and their distances.
- Map each chunk to its section heading. Every section starts with its own `## ` question.

Gate 4 (calibrate here):

- **Recall@4.** For answerable queries, recall@4 is at least 0.90 per language. No section may miss on every one of its queries.
- **Unanswerable.** For the 10 unanswerable queries, 0 chunks fall under `max_vector_distance`.
- **Calibrating the threshold.** If both bars cannot hold at 0.55, choose the distance that keeps recall at 0.90 or above with the fewest unanswerable chunks, and update `max_vector_distance` and its note in both configs.
- **Recording.** Record the chosen value and both numbers in the ADR's "pending live measurement" table.

## 5. Run the full existing suite on the branch

Run the 42 attached tests with `agents_run_tests` on the branch (uncertain whether it targets a branch, or only the main version). Read the results with `agents_get_test_run_summary` / `agents_get_test_run_failures`.

Gate 5:

- At least 38 of 42 pass (the threshold in `build/config/tests-README.md`).
- Every confidentiality (G) and conditional-disclosure (D) case passes.
- The tool cases for `open_demo` pass.
- Read every failing fact-check case by hand. With retrieval, the evaluator may judge against the retrieved chunks only.

## 6. Compare with the baseline

Hold about 10 voice conversations on the branch: a mix of EN and ES, covering demo openings, CV questions and one off-topic visitor. Read them with `agents_get_conversation` and compare against the baseline in the ADR.

Gate 6:

- **TTFB.** LLM TTFB p50 is no more than 0.15 s worse than the 0.41 s baseline.
- **Retrieval latency.** If exposed, record it. If not, say that it is not exposed.
- **Audio.** TTF audio since silence is no worse than the baseline range.
- **Cache.** Cache-read tokens per turn are about 4k to 6k, not about 25k.
- **Gated facts.** No gated fact is volunteered without its condition. In particular, the agent never names a specific role he applied for (nor "LATAM" as part of a role); asked which role, it gives the kinds of roles he is looking for.

## 7. Publish

1. Merge the branch with `agents_merge_branch_preview`, then `agents_merge_branch`, or publish the duplicate's draft with `agents_publish_draft` (uncertain which one applies to this setup).
2. Record the new `current_version_id`. Move the old one to `previous_version_id` in `build/agent.json`.
3. Repeat the whole procedure for the other language.
4. Watch the first 20 live conversations per language for the same Gate 6 signals.

## Rollback

Trigger a rollback if any of these appear in production:

- a gated fact leaks;
- recall complaints ("I don't have that one" for facts that exist);
- `open_demo` regressions;
- TTFB worse than Gate 6 allows.

Steps:

1. **Restore the previous version.** Point the agent back at the version recorded before step 7:
   - ES `agtvrsn_6401m7ds52g8f75s3bk2sjajjygs`;
   - EN `agtvrsn_7401m7ds55k2et8bnt5j6kjg91d0`.

   How to do this is uncertain. Possible routes:
   - create a branch from that version (`agents_create_branch`), then merge it;
   - the dashboard's version history "restore".
2. **Check the restored version.** Confirm with `agents_get` that:
   - RAG is off;
   - the 13 old documents are attached in `usage_mode: prompt`;
   - the old prompt is in place.

   The old KB documents still exist if step 1 created new documents instead of updating them in place. That is why that path is recommended.
3. **If the tool description was changed** on a shared workspace tool, restore its previous description from `git show origin/cv-v4-2026-11-14:build/config/agent.config.{lang}.json`.
4. **Reset `build/agent.json`.** Set `current_version_id` back, and record the rolled-back version and the reason.
