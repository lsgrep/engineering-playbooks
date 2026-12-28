# Engineering Playbooks

A guide for engineers and coding agents reviewing a change. Agents generate code at near-zero cost, making comprehension, verification and operation the bottleneck: demand a compact implementation alongside a sound contract. Cut anything that does not earn its weight, try to break what remains, then check the strongest reason your finding could be wrong.

## Engineering review lenses

[Read the playbook](playbooks/engineering-review-lenses.md) · [Use the agent skill](skills/engineering-review-lenses/SKILL.md) · [Run the examples](examples/README.md) · [Evaluate a reviewer](evals/README.md)

<!-- catalog:start -->
The [catalog](skills/engineering-review-lenses/SKILL.md#60-lenses-in-playbook-order) covers 60 lenses in 10 categories. Each entry includes a question, a failure example, a probe, a possible false alarm and a decision rule.
<!-- catalog:end -->

### Try a review

An upgrade works on an empty database. What happens when a customer has records that still reference an old table? The [SQLite example](examples/README.md#preserve-history-on-upgrade) reproduces two outcomes. One upgrade fails on startup. The other succeeds and loses history.

```sh
python3 examples/test_decisions.py -v
```

For your own change, choose a [review mode](playbooks/engineering-review-lenses.md#review-modes) or [start from a symptom](playbooks/engineering-review-lenses.md#pick-by-symptom). A migration review might start here.

> Compare the old and new readers on the oldest supported data. Check restart and rollback after a new write. Which user-visible guarantee breaks? Show the trigger, evidence, severity and most compact safe fix. Separate unverified concerns.

### Install the skill

The installer links the skill directory into Claude Code and Codex. Keep the checkout in place. To install for one project, pass its skills directory explicitly.

```sh
./scripts/install-skills.sh
# Or choose one or more destinations
./scripts/install-skills.sh /path/to/project/.agents/skills
```

### Compare review methods

The [evaluation suite](evals/README.md) includes 12 synthetic cases, a grading rubric and a scorer. Compare a generic prompt, a structured prompt, the original skill and the revised skill under the same conditions. In the [first pilot](evals/results/pilot.md), all four methods found all six defects in the development cases. The sample was too small to establish a winner.

### Contribute

Use Python 3.11+ and a Git checkout with history for the checks below. The scripts use the standard library.

```sh
python3 scripts/catalog.py --write
python3 scripts/catalog.py
python3 examples/test_decisions.py -v
python3 -B -m unittest discover -s evals
```

Edit the [canonical playbook](playbooks/engineering-review-lenses.md) and regenerate the index when headings change. A new lens should address a distinct failure that existing probes miss. Include a false positive and say what observation would change the decision. For another playbook, start from the [template](playbooks/_template.md) and follow the [contributor guidelines](AGENTS.md).

[MIT license](LICENSE)
