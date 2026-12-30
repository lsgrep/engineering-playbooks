"""Check the review lens entries, references, links and generated catalog summaries."""

import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SLUG = "engineering-review-lenses"
BOOK = ROOT / "playbooks" / f"{SLUG}.md"
SKILL = ROOT / "skills" / SLUG
GUIDE = ROOT / "docs" / "visual-guide.md"
SLIDES = ROOT / "docs" / "slides.html"
FIELDS = ["Core Question", "What it catches", "Probe", "False positives", "Decision rule"]
START, END = "<!-- catalog:start -->", "<!-- catalog:end -->"


def verify_playbook_link(link=SKILL / "playbook.md", book=BOOK):
    expected = book.resolve()
    if link.is_symlink():
        ok = link.resolve() == expected
    elif link.is_file():
        raw = link.read_text(encoding="utf-8").strip()
        ok = bool(raw) and "\n" not in raw and (link.parent / raw).resolve() == expected
    else:
        ok = False
    if not ok:
        raise ValueError(f"{link} must link to {book}")


def catalog(book_text=None):
    text = BOOK.read_text(encoding="utf-8") if book_text is None else book_text
    sections = {}
    seen = set()
    for section in re.split(r"^## ", text, flags=re.M):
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
            heading, _, entry_text = entry.partition("\n")
            name = heading.split(" *(")[0].strip()
            if not name or name in seen:
                raise ValueError(f"Missing or duplicate heading in {title}: {name}")
            seen.add(name)
            fields = re.findall(r"^- \*\*([^*]+)\*\* +\S", entry_text, flags=re.M)
            if fields != FIELDS:
                raise ValueError(f"{name} needs these fields in order: {', '.join(FIELDS)}")
            sections[title].append(name)
    if not seen:
        raise ValueError("No lens sections found")
    return sections, len(seen)


def verify_references(book_text, sections, count):
    lens_section = {name: title.split(".", 1)[0] for title, names in sections.items() for name in names}

    def resolve_lens(label, where):
        matches = [k for k in lens_section if k == label or label in k]
        if len(matches) != 1:
            raise ValueError(f"Unresolved or ambiguous lens {label!r} in {where}")
        return matches[0]

    triage = book_text.split("### Triage priority", 1)[1].split("### Pick by symptom", 1)[0]
    triage_items = [item.strip()
                    for raw in re.findall(r"^\| \d+ · [^|]+ \| [^|]+ \| \*\*[^*]+\*\* (.+) \|$", triage, flags=re.M)
                    for item in raw.split("·")]
    resolved_triage = [resolve_lens(item, "Triage priority") for item in triage_items]
    if len(resolved_triage) != count or set(resolved_triage) != set(lens_section):
        raise ValueError("Triage priority must cover every canonical lens exactly once")

    symptoms = book_text.split("### Pick by symptom", 1)[1].split("---", 1)[0]
    for label, sec in re.findall(r"([A-Za-z0-9'/×&\- ,.?]+?) \(§(\d+)\)", symptoms):
        canonical = resolve_lens(label.strip(), "Pick by symptom")
        if lens_section[canonical] != sec:
            raise ValueError(f"{label.strip()!r} cites §{sec} but lives in §{lens_section[canonical]}")

    guide = GUIDE.read_text(encoding="utf-8")
    if f"all {len(sections)} categories ({count} lenses)" not in guide:
        raise ValueError("Stale category or lens count in docs/visual-guide.md")
    covered = [[n.strip() for n in m.split("·")]
               for m in re.findall(r"^\*\*Lenses covered:\*\* \*([^*]+)\*", guide, flags=re.M)]
    if covered != list(sections.values()):
        raise ValueError("Stale 'Lenses covered' list in docs/visual-guide.md")

    slides = SLIDES.read_text(encoding="utf-8")
    stats = re.findall(r'<div class="stat-big">([^<]+)</div>', slides)
    if stats[:2] != [str(count), str(len(sections))]:
        raise ValueError("Stale lens or category count on docs/slides.html title slide")


def verify_links(root=ROOT):
    for md in sorted(root.rglob("*.md")):
        if ".git" in md.parts:
            continue
        stripped = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", stripped):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            rel = target.split("#", 1)[0]
            if rel and not (md.parent / rel).exists():
                raise ValueError(f"Broken link {target!r} in {md.relative_to(root)}")
    slides = (root / "docs" / "slides.html").read_text(encoding="utf-8")
    for target in re.findall(r'(?:src|href)="([^"]+)"', slides):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        if not (root / "docs" / target.split("#", 1)[0]).exists():
            raise ValueError(f"Broken asset or link {target!r} in docs/slides.html")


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
    verify_playbook_link()
    book_text = BOOK.read_text(encoding="utf-8")
    sections, count = catalog(book_text)
    index = [f"## {count} lenses in playbook order", ""]
    guide_dir = []
    for title, names in sections.items():
        short = title.removesuffix(" Lenses")
        index.append(f"- **{short}** {' · '.join(names)}")
        num, label = short.split(". ", 1)
        anchor = re.sub(r"[^a-z0-9 -]", "", title.lower()).replace(" ", "-")
        guide_dir.append(f"{num}. **[{label} ({len(names)})](../playbooks/{SLUG}.md#{anchor})** — {' · '.join(names)}")
    sync(SKILL / "SKILL.md", "\n".join(index), args.write)
    summary = (f"The [catalog](skills/{SLUG}/SKILL.md#{count}-lenses-in-playbook-order) covers "
               f"{count} lenses in {len(sections)} categories. Each entry includes a question, "
               "a failure example, a probe, a possible false alarm and a decision rule.")
    sync(ROOT / "README.md", summary, args.write)
    sync(GUIDE, "\n".join(guide_dir), args.write)
    verify_references(book_text, sections, count)
    verify_links()
    print(f"Verified {count} lenses in {len(sections)} categories.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
