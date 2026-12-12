# Auditing Evidence Verification in Public Health RAG

This archive supports CSC5051 D9. It contains the fixed historical evidence snapshot, evaluation inputs, recorded system outputs, provisional common-model judgments and the offline code needed to reproduce the main tables.

## Research question and result

Can claim verification increase supported, complete answers while preserving coverage? Plain RAG, ordinary review, and span verification share the same passages and initial draft. The study evaluates 70 held-out base questions and 20 diagnostic scenarios over two repetitions.

Under the common AI evaluation, Verify answered fewer base questions in both runs. Its paired supported-and-complete answer rate was 3.7 percentage points lower than plain RAG (95% document-cluster bootstrap interval: −8.6 to +0.8 points, 67 complete pairs). [The main metrics](expected/corrected_metrics.json) and [diagnostic tables](expected/diagnostic_tables.json) include denominators and unresolved outcomes. The [annotated-span recovery proxy](expected/retrieval_annotation_recovery_proxy.json) counts 114 of 116 marked spans in the top five passages for the 68 base questions with required-span annotations.

Open [Evidence Explorer](demo.html) locally to inspect the H10 evidence and rejection trace. See [the replay environment](ENVIRONMENT.md) for the runtime and recorded model identifiers.

## Reproduce from a fresh clone or extraction

Use Python 3.9 or later. From the extracted archive root run

```sh
python3 -X utf8 -S -B reproduce.py
```

No API key, network access, or third-party package is required. The replay blocks socket access. It checks archive hashes, repeats all 70 BM25 top-five searches, replays quote recovery and the verification gate for 179 standard scenario runs, preserves one recorded ordinary-revision format failure, and rebuilds all 540 assessment rows. It matches the corrected main table, three paired document-cluster contrasts, 12 diagnostic rows, the H10 gate decision and three system cost estimates against the reference exports. Cost estimates use historical rates and cache usage and exclude the shared grader. Unresolved labels are preserved. This is archival replay of observed model replies. An API rerun would be a new stochastic experiment.

## Run in PyCharm on Windows

1. Extract the ZIP and open the entire **D9_Offline_Reproduction** folder in PyCharm.
2. Set the project interpreter to an existing local Python 3.9 or later.
3. Select **D9 1 Formal Reproduction** in the top-right configuration list and click Run.
   The bundled configurations set the working directory and start Python in UTF-8 mode.
4. Check for 70 replayed base retrievals, 540 rebuilt assessment rows, and zero model calls.
   Open `demo.html` in a browser to inspect the H10 evidence trail.

When opening the project for the first time, PyCharm may ask you to confirm the source of the extracted folder.

## Exploratory follow-ups

- **D9 2 Verify v4 Replay** runs `replay_completion.py`. It reuses the archived inputs and recorded completion assessments. H10 is recovered, and the other two cases that trigger the recheck still abstain.
- **D9 3 Review v2 Demo** runs `review_evidence_demo.py`. It processes saved demonstration revisions and exposes the actual quotes and the reasons for substantive edits.
- Run `validate_optimization_effects.py` in the same directory with the same interpreter options for the targeted checks. The implementation tests are `test_review_v2.py` and `test_completion_gate.py`.

The follow-ups are offline demonstrations. The main results remain those of the original formal comparison.

## Archive contents

- `reproduce.py` is the single entry point.
- `rag/` groups the archived retrieval, prompt construction, citation recovery and verification code.
- `evaluation/` groups the archived evaluation, corrected primary metric and diagnostic logic.
- Imports and project-root lookup were adjusted for the directory layout. Frozen model outputs, evaluation inputs, metrics, and the calculation logic are preserved.
- `data/corpus.jsonl` is the 895-fragment index. `data/formal_dataset_v1/scenarios.jsonl` contains 90 scenario definitions and exact generation evidence. The reference excerpts and source-title keys support scoring and clustered analysis. Reference fields are separate from system inputs.
- `formal_protocol_v1/` and `formal_grading_profile_v2/` describe the comparison and grading. The schema amendment records how the experiment retained a malformed provider reply as an operational failure.
- `results/formal_experiment_v1/` contains the fields needed for replay from all 180 system and assessment records. Shared drafts, actual answer text, citations, branch outputs, audit records and review labels retain their original values. Review files disclose the anonymisation mapping and are intended for use after any manual review.
- `expected/` contains the original common-model rows, corrected primary metrics, diagnostic results and a separately labelled post-hoc view. `demo.html` presents four archived examples and their source spans.
- `data/base_usage.json` contains formal-run token counts and rate information for the system-only cost comparison.
- `archive_sha256.json` identifies replay inputs and code. `REPLAY_VERIFICATION.json` records the clean-extraction check.

The archive excludes credentials, private billing records, individual reviewer submissions, and unnecessary provider request identifiers. The model labels describe the API aliases used on the run, and the evaluator's outputs remain provisional. Clinical truth was outside the evaluation.

## Data attribution

The benchmark and questions are adapted from PubHealthBench by Joshua Harris and colleagues. The [data card](https://huggingface.co/datasets/Joshua-Harris/PubHealthBench) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the dataset and identifies the separate [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) for the UK government source fragments. Contains public sector information licensed under the Open Government Licence v3.0. The prepared corpus deduplicates source fragments, selects question families, creates controlled variants, and adds proposed evaluation references. No institutional endorsement is implied.

Reference paper: [Healthy LLMs? Benchmarking LLM Knowledge of UK Government Public Health Information](https://arxiv.org/abs/2505.06046).
