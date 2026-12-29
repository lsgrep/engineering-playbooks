# Agent and contributor guidelines

1. Give each lens a falsifiable **Core Question**, concrete **What it catches** examples, a runnable **Probe**, plausible **False positives** and a **Decision rule**. Link public incidents to original reports. State assumptions, units and limitations for numerical models.
2. Keep full references and prompts in `playbooks/<slug>.md`. Register each new playbook and companion skill in `README.md`. Skills need a `SKILL.md` with YAML name and description, an execution protocol and a `playbook.md` symlink to the canonical document. The installer links the whole directory so the reference resolves from the checkout.
3. Keep the review catalog in sync. Run `python3 scripts/catalog.py --write` after changing headings, then run the checks in [README.md](README.md). Edit generated sections through the playbook or generator.
4. Keep expected findings and test probes out of reviewer inputs, including playbook and skill examples. Develop on the dev split and reserve holdout cases for a frozen comparison. Distinguish fixture tests from measured review outcomes.
5. Keep code and prose compact. Because agents generate code cheaply, unnecessary wrappers, speculative flags and tangled state are P0/P1 defects to collapse rather than P2/P3 debt to defer; prefer replacing bloat with a direct implementation over layering a small diff onto it.
