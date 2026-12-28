"""Check the review lens entries and regenerate the two catalog summaries."""

import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SLUG = "engineering-review-lenses"
BOOK = ROOT / "playbooks" / f"{SLUG}.md"
SKILL = ROOT / "skills" / SLUG
FIELDS = ["Core Question", "What it catches", "Probe", "False positives", "Decision rule"]
START, END = "<!-- catalog:start -->", "<!-- catalog:end -->"


def catalog():
    sections = {}
    seen = set()
    for section in re.split(r"^## ", BOOK.read_text(encoding="utf-8"), flags=re.M):
        title, _, body = section.partition("\n")
        if not re.fullmatch(r"\d+\. .+ Lenses", title):
            if "- **Core Question**" in body:
                raise ValueError(f"Expected a numbered section ending in 'Lenses': {title}")
            continue
        entries = re.split(r"^### ", body, flags=re.M)[1:]
        if not entries or title in sections:
            raise ValueError(f"Missing lenses or duplicate section in {title}")
        sections[title] = []
        for entry in entries:
            heading, _, text = entry.partition("\n")
            name = heading.split(" *(")[0].strip()
            if not name or name in seen:
                raise ValueError(f"Missing or duplicate heading in {title}: {name}")
            seen.add(name)
            fields = re.findall(r"^- \*\*([^*]+)\*\* +\S", text, flags=re.M)
            if fields != FIELDS:
                raise ValueError(f"{name} needs these fields in order: {', '.join(FIELDS)}")
            sections[title].append(name)
    if not seen:
        raise ValueError("No lens sections found")
    return sections, len(seen)


def sync(path, summary, write):
    current = path.read_text(encoding="utf-8")
    before, _, rest = current.partition(START)
    _, end, after = rest.partition(END)
    if not end or current.count(START) != 1 or current.count(END) != 1:
        raise ValueError(f"Invalid catalog markers in {path}")
    expected = f"{before}{START}\n{summary}\n{END}{after}"
    if current != expected:
        if not write:
            raise ValueError(f"Stale catalog in {path.name}. Run python3 scripts/catalog.py --write")
        path.write_text(expected, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update generated summaries")
    args = parser.parse_args()
    link = SKILL / "playbook.md"
    if not link.is_symlink() or link.resolve() != BOOK:
        raise ValueError(f"{link} must link to {BOOK}")
    sections, count = catalog()
    index = [f"## {count} lenses in playbook order", ""]
    for title, names in sections.items():
        index.append(f"- **{title.removesuffix(' Lenses')}** {' · '.join(names)}")
    sync(SKILL / "SKILL.md", "\n".join(index), args.write)
    summary = (f"The [catalog](skills/{SLUG}/SKILL.md#{count}-lenses-in-playbook-order) covers "
               f"{count} lenses in {len(sections)} categories. Each entry includes a question, "
               "a failure example, a probe, a possible false alarm and a decision rule.")
    sync(ROOT / "README.md", summary, args.write)
    print(f"Verified {count} lenses in {len(sections)} categories.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
