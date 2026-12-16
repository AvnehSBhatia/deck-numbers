# The numbers behind our deck

Per-task results and costs for every number in our pitch deck, 7 to 16 December 2026. Each section says which file
holds each number. One run of every arm unless a section says otherwise.

## Research questions (one A100, 7 and 8 Dec)

400 questions from HotpotQA and MuSiQue (ids in `research/same-docs/question_ids.json`). Every model gets the same 2
paragraphs for each question. The score is F1, word overlap with the reference answer, out of 100.

| Number in the deck | File |
|---|---|
| Our 9B (a fine-tune of Qwen3.5-9B) 70.0 against GPT-6 Astra's 77.6, so 90% of Astra; plain Qwen3.5-9B 69.4 | `research/same-docs/score_all.json` (the `astra400` rows); per-question scores in `*_same.rows.jsonl` |
| Each correct answer costs us about 1/200 of Astra's price | Our 9B answered 2,000 questions in 73.9 s on one A100 (`Our-9B_same_meta.json`). At $1.77 an hour that is $0.000026 per correct answer, against Astra's bill of $0.00532 (`score_all.json`) |
| Qwen3.5 sizes from 0.8B to 35B-A3B on the same questions | `research/size-sweep/sizes_table.json`, `score_sizes.json` |

The `model` field in both 9B meta files is the name the server used for both runs, not the model.

## Coding: ScienceAgentBench, 102 tasks

Scored with the benchmark's own eval programs. 64 tasks produce a figure, which GPT-4o judges as the benchmark
specifies (`openai/gpt-4o-2024-05-13`, 3 samples a figure, the benchmark's prompt). The **checked set** is the 30
non-figure tasks whose reference program passes in our scoring environment (`coding/2026-12-13-studio/gold_check/`).
A miss on the other 8 non-figure tasks says nothing about the model.

### 8 Dec: models served on a rented A100

`coding/2026-12-08-a100/success_by_task.json`, all 102 tasks, figure tasks judged:

| Arm | Solved |
|---|---|
| Plain Qwen3.5-9B, one call per task (`qwen35_9b_direct`) | 6 |
| Qwen3.5-9B in our stack (`qwen35_9b_harness_v3`; an earlier version, `_v2`, also 24) | 24 |
| Our first fine-tune of Qwen3.5-9B in our stack (`our9b_harness_v3`) | 11 |
| Qwen3.5-35B-A3B in our stack | 28 |
| GPT-6 Astra, one call per task | 39 |

6 to 24 is one call against an agent that runs and fixes its own code. It is not a gain of our stack alone (see
the Qwen3.5-9B comparison with OpenHands below).

### 13 to 16 Dec: models from inference providers, scored in a Linux VM on a Mac Studio

| Number in the deck | File |
|---|---|
| All 102, figures judged: our stack with hosted Qwen4-35B-A3B 44 and 40 (two identical runs), Astra one call 40, OpenHands with the same Qwen4 37 | `judged.json` |
| About 1/30 of Astra's cost per solved task: ours $0.0086 and $0.0082 with sandbox CPU, Astra $0.258; OpenHands $0.019 | `judged.json` (`total_per_solve_all102`) |
| Checked set: five runs of ours 10 to 12, Astra one call 11, Haiku 5.5 8, GPT-6 Luna 6, DeepSeek V4 Flash 5, Qwen4 one call 3, OpenHands with Qwen4 11 | `nonfigure.json`, `nonfigure_q9.json`, `judged.json` |
| Qwen3.5-9B, same host and day: ours 8 of the checked 30, OpenHands 4 (p = 0.29); OpenHands $0.0417 a task against our $0.0166 | `nonfigure_q9.json`, `token_cost_q9.json`, `oh_q9/`, `prov_q9_pi_w8/` |
| Astra's bill per coding task ($0.101 mean, OpenRouter) | `coding/astra-bill/log.jsonl` |

Each arm's folder has `eval.jsonl` (per-task scores) and `provider_cost.json` (billed cost, tokens, and sandbox CPU at
$0.04 per task-hour of wall time). OpenHands and the Qwen3.5-9B arm also keep `log.jsonl` (tokens and cost per task).

Arm names:
- `prov_q4*`: our stack with hosted Qwen4-35B-A3B. `flex` is PrimeIntellect's flex host, `on` and `off` are Qwen's
  thinking setting, `w8` is a setting that reuses more of the prompt cache, and `r2` is a repeat of `w8`. `prov_q4` alone
  went to the cheapest-priced host, which has no prompt cache.
- `oh_q4`, `oh_q9`: OpenHands (openhands-sdk 1.69.0, its own ScienceAgentBench prompt, 30 steps, one container per
  task), with the same model, host and sampling as our run it is compared with.
- `*_direct`: one call per task, the benchmark's direct mode.
- `prov_q9_pi_w8`, `oh_q9`: Qwen3.5-9B on PrimeIntellect bf16 (the cheaper flex host for this model has no tool
  calls). This host returned no reasoning tokens, so thinking was off. Figure tasks in these two arms are not judged.
  A spend cap stopped OpenHands' first pass on 64 tasks; those 64 were rerun from scratch (`oh_q9/rerun_ids.txt`),
  and their cost counts only the rerun.

## Unit economics on an A100

`economics/coding_unit_economics.json`: cost per coding task with a full queue, break-even load at a given price, and
the paired tests behind the 8 Dec comparisons.

## How to read these

- One run per arm. Two identical runs of ours scored 44 and 40, so read gaps of about 4 tasks as noise. Paired sign
  tests are in `judged.json` and `nonfigure*.json`.
- Qwen4 in our stack ties Astra on coding; it does not beat it. OpenHands with the same model also ties ours. Our
  measured edge is cost.
- The cheaper lab models, one call each, cost about what we do per solved task and solve fewer of the checked 30. On
  30 tasks that gap is not significant.

## Recompute

```bash
python3 scripts/token_cost.py --runs coding/2026-12-13-studio/oh_q9 coding/2026-12-13-studio/prov_q9_pi_w8 --prices coding/2026-12-13-studio/prices_q9_2026-12-14.json
```

`scripts/compare_nonfigure.py` and `scripts/compare_judged.py` rebuild `nonfigure*.json` and `judged.json`. They need
ScienceAgentBench's task file, which says which tasks produce a figure. Get it from the benchmark's publishers.

## Not here

Our stack's code, prompts and library; generated programs and message logs; and benchmark text (ScienceAgentBench,
HotpotQA and MuSiQue: get them from their publishers).
