# Compare review methods

Can the skill find defects that a short prompt misses without raising more false alarms? Each case gives a reviewer a small Python implementation and its contract. Some implementations satisfy the contract. The answer key and executable checks stay with the evaluator.

Read the [pilot results and limitations](results/pilot.md) or run a comparison below.

The runner prepares packets and scores human grades. It makes no model calls. Use Python 3.11+ and a Git checkout containing [the original skill and playbook](https://github.com/lsgrep/engineering-playbooks/tree/677e169ce4d411f27d6f6b6ac118168210fb624c). A shallow clone may need `git fetch --unshallow origin`.

## 1. Prepare the comparison

Run from the repository root. The first command checks the fixtures, packet boundaries and scorer. Passing those tests says nothing about reviewer quality.

```sh
python3 -B -m unittest discover -s evals
trial="$(mktemp -d)/dev"
python3 evals/run.py prepare "$trial" --repeats 2
```

Each repeat gives each case to all four variants. The runner shuffles assignments and copies regular files to a new directory outside the checkout.

| Variant | Instructions |
|---|---|
| Generic | Review this code for important issues. |
| Structured | Same request, plus concrete regressions, evidence and severity. |
| Original | Follow the skill and playbook from Git commit `677e169` (or `--baseline-rev`). |
| Revised | Follow the skill and playbook from the current working tree. |

Keep the three splits separate. All cases are public and synthetic. They can expose a regression here, but cannot establish general model performance.

- The default `dev` split includes seven cases. Case 02 closely resembles the cache example in both playbooks. It tests whether the reviewer can apply the example.
- Use `--split paired` for two pairs of PR reviews. Each pair has identical code and different contracts. Cases 11 and 12 test a regression. Cases 13 and 14 test whether added code earns its weight. Give each review to a fresh reviewer. Check whether the method both reports the defect where the contract makes it one and clears the valid implementation.
- Freeze the candidate, rubric and budgets before using `--split holdout` on three additional cases. Keep their answers outside the development loop.

## 2. Collect reviews

For each directory under `$trial/inputs/`, give a fresh reviewer **only that directory** in an isolated workspace and use `prompt.md` as the request. Disable network access, installed review skills and prior conversation history. Keep the model version, tool access, time and token limits identical. `trial.json` records the split and Git revisions; record the runtime settings alongside it.

Save each response in `$trial/grading/reviews/<ID>.md`, using the packet ID such as `r001`. Remove explicit variant labels and model metadata. Preserve the substance of the response. Optionally fill in `tokens` (total input and output), `seconds` (wall time) and `calls` (tool calls) in the private `manifest.json`. Include the cost of reading the skill. Leave missing usage as `null`.

## 3. Grade before revealing assignments

Give the grader only the `grading/` directory and this rubric. The response style may still suggest a variant. Use the snapshot in `cases/` and `answers.json` to grade each review in `grades.json`.

1. Match by **trigger, mechanism and consequence**. A vague warning about concurrency earns no match. Count a defect once per review even when repeated. Omit missed IDs.
2. Record the reviewer's stated severity. Map critical, high, medium and low to P0 through P3. Use `null` when absent or ambiguous. Missing severity counts as an incorrect rating.
3. Give `evidence: true` for a reproducible demonstration or a specific code trace showing how the contract fails. A file reference alone earns `false`.
4. Count distinct unsupported defect claims as `false_positives`. Ignore purely cosmetic preferences on code that is already compact. If a review uncovers a real defect missing from the key, verify it and revise the fixture and key before rerunning all variants.
5. Enter `"matches": {}` and `"false_positives": 0` for a review reporting no defects. For a timeout with no answer, also set `"timed_out": true`. Timeouts count as missed defects and are excluded from the clean false-positive rate. Leave unfinished grades at `null` so scoring fails.

For example, this **illustrative** grade credits one finding and counts one additional false claim. Use the actual case and finding IDs from the trial.

```json
{
  "r001": {
    "case": "NN",
    "timed_out": false,
    "matches": {"NN-a": {"severity": "P2", "evidence": true}},
    "false_positives": 1
  }
}
```

## 4. Compare results

```sh
python3 evals/run.py score "$trial"
```

The scorer pools counts across cases and repeats within each variant. Read each rate alongside the sample size. Inspect disagreements on high-impact defects individually.

| Metric | Calculation |
|---|---|
| Completion | Completed reviews and timeouts out of all assigned reviews |
| Precision | Matches divided by matches plus false claims |
| Recall | Matches divided by expected findings across all reviews |
| Clean false-positive rate | Fraction of completed clean reviews with at least one false claim |
| Severity accuracy | Fraction of matches with the expected severity |
| Evidence rate | Fraction of matches supported by a demonstration or trace |
| Usage per match | Total tokens, seconds or tool calls for all reviews divided by matches |

A zero denominator produces `null`. Missing usage in any review leaves that unit unavailable for the variant. The prompts differ in whether they ask for severity, so accuracy measures what the reviewer actually reported.
