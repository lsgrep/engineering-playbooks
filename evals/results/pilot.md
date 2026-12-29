# Review pilot

**The short prompts caught every seeded bug in the development cases.** These examples are useful checks of the workflow. The pilot gives no evidence that a longer prompt finds more defects.

It tested the skill at `a1a6253`, with 49 lenses and an earlier severity scale. The current skill, including its rule that unjustified bloat is P0 or P1, has not been measured.

## Seven development cases

Each method reviewed five defective implementations containing six defects in total and two clean controls. All 28 reviews finished. Each matched finding included a trace or demonstration.

| Method | Found | False claims | Clean cases flagged | Severity matched |
|---|---|---|---|---|
| Generic | 6/6 | 0 | 0/2 | 3/6 |
| Structured | 6/6 | 0 | 0/2 | 3/6 |
| Original skill | 6/6 | 0 | 0/2 | 3/6 |
| Revised skill | 6/6 | 0 | 0/2 | 5/6 |

The revised skill matched the rubric on both bounded costs, excess retries and a lookup surcharge. It explicitly defines a priority scale. The other prompts leave more room for interpretation. The scoring rule counts a missing or ambiguous label as a mismatch.

| Finding | Key | Generic | Structured | Original | Revised |
|---|---|---|---|---|---|
| 01-a | P1 | P0 | P0 | P0 | P0 |
| 02-a | P1 | P1 | P1 | P1 | P1 |
| 04-a | P2 | P1 | P1 | P1 | P2 |
| 05-a | P1 | P1 | P1 | P1 | P1 |
| 07-a | P1 | P1 | P1 | P1 | P1 |
| 07-b | P2 | P3 | P3 | Unspecified | P2 |

All reviewers called the irreversible upgrade loss critical. The key assigned P1 at the time, consistent with a pre-release review under the scale then in use. The task omitted deployment status. We clarified that the upgrade has yet to ship for future runs and left these grades unchanged. The key now assigns P0, because the current scale rates irreversible loss as P0 and makes no exception for changes that have yet to ship.

## Two reviews of the same change

After the development run, we tried two search contracts with identical code at `455e7b1`. When each shard returns one hit per document, taking its first *k* hits preserves the global ranking. When one document can produce multiple hits on a shard, the same cutoff can hide a qualifying document.

**All four methods reached the correct decision on both cases.** Each accepted the safe contract, demonstrated the regression in the other and made zero unsupported claims. Structured and revised reviews matched the P1 rating. Generic and original reviews called the change blocking without a severity label.

Each of the eight reviews used a fresh Codex agent with a budget of eight tool calls and 180 words. A separate grader received the responses without the assignment key. Keep this comparison separate from the development run because the context and budgets differed.

## How to interpret the pilot

In the development run, each method had its own Codex agent that reviewed all seven cases in one context, in case order. The agents received only their assigned inputs and instructions to use local tools. Each had a budget of 25 tool calls for the batch and 180 words per response. The skill and playbook correspond to `a1a6253` for the revised method and `677e169` for the original. A separate agent graded the responses against the [rubric](../README.md#3-grade-before-revealing-assignments) without the assignment key. The scorer aggregated the grades.

Each method ran once per case. The cache example resembles a development case. Review style may reveal the method to a grader, and severity agreement depends on the scale. Exact model build, token counts, elapsed times and tool usage were unavailable for comparison. The three holdout cases were excluded. Use [fresh reviewers and multiple repeats](../README.md) for a controlled comparison.
