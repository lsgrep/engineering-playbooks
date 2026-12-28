# Engineering Playbooks

Sharp mental models, first-principles review lenses, and prompt recipes for interrogating software systems—written for both **engineers** (`playbooks/`) and **coding agents** (`skills/`).

Generic prompts like *"review this"* or *"optimize performance"* accept an existing architecture as a given and produce surface-level patches. Every playbook in this repository is designed to question **system premises**, expose accidental complexity, and ground analysis in physical reality (bytes moved, state invariants, failure modes, and operational blast radius).

---

## Playbooks

| Playbook | Focus | Agent Skill |
|---|---|---|
| **[Engineering Review Lenses & First-Principles Playbook](playbooks/engineering-review-lenses.md)** | 49 high-leverage lenses across Architecture, Distributed Systems Correctness, Performance & Mechanical Sympathy, Day-2 Operations, Overload & Recovery, Change & Evolution, Security & Trust, Evidence & Verification, and AI & Agent Systems + a symptom table, a worked example, and prompt recipes. | [`skills/engineering-review-lenses`](skills/engineering-review-lenses/SKILL.md) |

---

## Repository Layout

```text
engineering-playbooks/
├── playbooks/                         # Human-readable playbooks & prompt recipes
│   ├── _template.md                   # Starter template for new playbooks
│   └── engineering-review-lenses.md   # First-principles review lenses
├── skills/                            # Companion SKILL.md packages for coding agents
│   └── engineering-review-lenses/
│       ├── SKILL.md
│       └── playbook.md                # Symlink to the full playbook, so installed skills can read it
└── scripts/
    └── install-skills.sh              # Symlink skills into ~/.claude/skills & ~/.codex/skills
```

---

## Using with Coding Agents

Link all skills in this repository into your local Claude Code and Codex skill directories:

```bash
./scripts/install-skills.sh
```

Or pass custom target directories (e.g., workspace `.agents/skills`):

```bash
./scripts/install-skills.sh /path/to/project/.agents/skills
```

---

## Adding a New Playbook

1. Copy [`playbooks/_template.md`](playbooks/_template.md) to `playbooks/<slug>.md`.
2. Ground every mental model in a **Core Question**, concrete **What it catches** examples, and a **Probe** someone can run—no abstract filler.
3. If the playbook should also be invokable as an agent workflow, add `skills/<slug>/SKILL.md`, symlink the playbook next to it as `playbook.md`, and index both in the table above.

## License

[MIT](LICENSE)
