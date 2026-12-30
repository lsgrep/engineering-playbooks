# Engineering Playbooks

Review a pull request by testing what could break. Pick a question from the playbook, run its probe, and check for false positives before reporting a bug. Use it by hand or install the code review skill for Claude Code, Codex and Antigravity (`agy`).

## Engineering review lenses

[Read the playbook](playbooks/engineering-review-lenses.md) · [Illustrated team guide](docs/visual-guide.md) · [Slide deck](docs/slides.html) · [Use the agent skill](skills/engineering-review-lenses/SKILL.md) · [Run the examples](examples/README.md) · [Evaluate a reviewer](evals/README.md)

<!-- catalog:start -->
The [catalog](skills/engineering-review-lenses/SKILL.md#60-lenses-in-playbook-order) covers 60 lenses in 10 categories. Each entry includes a question, a failure example, a probe, a possible false alarm and a decision rule.
<!-- catalog:end -->

[![Surface Checklist Review vs. First-Principles Lens Review](docs/images/02-checklist-vs-lens.svg)](docs/visual-guide.md)

### Visual guide & slide deck

Walk through all 10 categories with 18 diagrams and 25 worked examples in the [illustrated team guide](docs/visual-guide.md), or present live with the [24-slide interactive HTML deck](docs/slides.html) (`open docs/slides.html`).

| The 4 Triage Gates | Metastable Failure |
| :---: | :---: |
| [![The 4 Triage Gates of Engineering Review](docs/images/01-triage-gates.svg)](docs/visual-guide.md#the-four-triage-gates) | [![Metastable Failure: Why Systems Stay Down After the Fault Heals](docs/images/06-metastable-retry-storm.svg)](docs/visual-guide.md#6-overload--recovery-4-lenses) |

### Try a review

Can a migration succeed and still delete customer reports? Run the [SQLite example](examples/README.md#preserve-history-on-upgrade) with Python 3. It uses in-memory databases and needs no extra packages.

```sh
git clone https://github.com/lsgrep/engineering-playbooks.git
cd engineering-playbooks
python3 examples/test_decisions.py Migration -v
```

All three tests should pass. Two reproduce the bug. With foreign keys on, a saved approval blocks the upgrade, while reports without approvals disappear silently. With foreign keys off, which is SQLite's default, approved reports disappear too. The third checks that keeping the old tables preserves history across two runs.

For your own change, choose a [review mode](playbooks/engineering-review-lenses.md#review-modes) or [start from a symptom](playbooks/engineering-review-lenses.md#pick-by-symptom). A migration review might start here.

> Compare the old and new readers on the oldest supported data. Check restart and rollback after a new write. Which user-visible guarantee breaks? Show the trigger, evidence, severity and most compact safe fix. Separate unverified concerns.

### Install the skill

The installer links the skill directory into Claude Code, Codex and Antigravity (`agy`). Keep the checkout in place. To install for one project, pass its skills directory. Claude Code reads `.claude/skills`; Codex and Antigravity read `.agents/skills`.

```sh
./scripts/install-skills.sh
# Or choose one or more destinations
./scripts/install-skills.sh /path/to/project/.claude/skills /path/to/project/.agents/skills
```

### Compare review methods

The [evaluation suite](evals/README.md) includes 14 synthetic cases, a grading rubric and a scorer. Compare a generic prompt, a structured prompt, the original skill and the revised skill under the same conditions. In the [first pilot](evals/results/pilot.md), all four methods found all six defects in the development cases. The sample was too small to establish a winner. It tested an earlier version with 49 lenses and a different severity scale, so the current skill has no measured results yet.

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
