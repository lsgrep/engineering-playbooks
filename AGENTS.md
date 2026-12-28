# Agent & Contributor Guidelines

When adding or editing playbooks and skills in this repository:

1. **Premises over platitudes:** Every lens or mental model must include a falsifiable **Core Question**, concrete **What it catches** production failure modes, and a **Probe** that someone can run. Link public incidents to the original report. Avoid generic advice ("write clean code", "add monitoring").
2. **Dual human + agent utility:**
   - Put full reference documents and prompt tables in `playbooks/<slug>.md`.
   - When adding a companion agent skill, create `skills/<slug>/SKILL.md` with YAML frontmatter (`name`, `description`) and an actionable execution protocol, and symlink the playbook next to it as `playbook.md`. A relative link out of the skill folder breaks once the skill is installed.
3. **Keep the catalog updated:** Register every new playbook and skill in `README.md`. Keep the lens list and count the same in the playbook, its skill, and `README.md`.
