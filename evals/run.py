"""Prepare isolated review packets and score manually graded reviews."""
import argparse
import json
import math
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ORIGINAL = "677e169ce4d411f27d6f6b6ac118168210fb624c"
SKILL = "skills/engineering-review-lenses/SKILL.md"
PLAYBOOK = "playbooks/engineering-review-lenses.md"
BASE = "Review this code for important issues."
WITH_SKILL = BASE + " Follow the review protocol in SKILL.md using the local playbook.md."
PROMPTS = {
    "generic": BASE,
    "structured": BASE + " Report concrete regressions with evidence and severity.",
    "original": WITH_SKILL,
    "revised": WITH_SKILL,
}
USAGE = ("tokens", "seconds", "calls")


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def schedule(answers, repeats):
    return [(case, variant, r) for case in answers for variant in PROMPTS
            for r in range(1, repeats + 1)]


def prepare(out, split, repeats, baseline_rev=ORIGINAL):
    if out == ROOT or ROOT in out.parents:
        raise ValueError("Choose a new directory outside the repository.")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("Choose an empty or new directory.")
    if repeats < 1:
        raise ValueError("Use at least one repeat.")
    answers = {k: v for k, v in load(HERE / "answers.json").items() if v["split"] == split}
    if not answers:
        raise ValueError(f"No cases in split {split}.")
    baseline_sha = subprocess.check_output(
        ["git", "rev-parse", f"{baseline_rev}^{{commit}}"], cwd=ROOT, text=True
    ).strip()
    revised_sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    revised_dirty = bool(subprocess.check_output(
        ["git", "status", "--porcelain", "--", SKILL, PLAYBOOK], cwd=ROOT, text=True
    ).strip())
    files = {"SKILL.md": SKILL, "playbook.md": PLAYBOOK}
    references = {
        "original": {name: subprocess.check_output(
            ["git", "show", f"{baseline_sha}:{path}"], cwd=ROOT
        ) for name, path in files.items()},
        "revised": {name: (ROOT / path).read_bytes() for name, path in files.items()},
    }
    out.mkdir(parents=True, exist_ok=True)
    grading = out / "grading"
    (grading / "reviews").mkdir(parents=True)
    save(grading / "answers.json", answers)
    for case in answers:
        target = grading / "cases" / case
        target.mkdir(parents=True)
        for name in ("task.md", "subject.py"):
            (target / name).write_bytes((HERE / "cases" / case / name).read_bytes())

    jobs = schedule(answers, repeats)
    random.SystemRandom().shuffle(jobs)
    manifest, grades = {}, {}
    for number, (case, variant, repeat) in enumerate(jobs, start=1):
        token = f"r{number:03}"
        packet = out / "inputs" / token
        packet.mkdir(parents=True)
        for src in (grading / "cases" / case).iterdir():
            (packet / src.name).write_bytes(src.read_bytes())
        prompt = (PROMPTS[variant] + "\nRead task.md for the contract and subject.py for the code. "
                  "Use only the supplied files and local tools.\n")
        (packet / "prompt.md").write_text(prompt, encoding="utf-8")
        for name, content in references.get(variant, {}).items():
            (packet / name).write_bytes(content)
        manifest[token] = {"variant": variant, "case": case, "repeat": repeat,
                           **dict.fromkeys(USAGE)}
        grades[token] = {"case": case, "matches": None, "false_positives": None, "timed_out": False}
    save(out / "trial.json", {"split": split, "repeats": repeats,
                              "baseline_rev": baseline_sha, "revised_rev": revised_sha,
                              "revised_dirty": revised_dirty})
    save(out / "manifest.json", manifest)
    save(grading / "grades.json", grades)
    print(f"Prepared {len(jobs)} packets in {out / 'inputs'}")


def ratio(n, d):
    return round(n / d, 4) if d else None


def summarize(rows, grades, answers):
    tp = fp = total = clean = flagged = severity = evidence = timeouts = 0
    for token, row in rows.items():
        grade = grades[token]
        matches, extra = grade["matches"], grade["false_positives"]
        timed_out = grade.get("timed_out", False)
        if type(timed_out) is not bool or (timed_out and (matches or extra)):
            raise ValueError(f"{token}: a timeout cannot have findings.")
        timeouts += timed_out
        if (grade["case"] != row["case"] or not isinstance(matches, dict)
                or type(extra) is not int or extra < 0):
            raise ValueError(f"{token}: incomplete or invalid grade.")
        expected = {f["id"]: f["severity"] for f in answers[row["case"]]["findings"]}
        for key, match in matches.items():
            if (key not in expected or not isinstance(match, dict)
                    or "severity" not in match or "evidence" not in match
                    or match["severity"] not in (None, "P0", "P1", "P2", "P3")
                    or type(match["evidence"]) is not bool):
                raise ValueError(f"{token}: invalid match {key}.")
            severity += match["severity"] == expected[key]
            evidence += match["evidence"]
        tp += len(matches)
        fp += extra
        total += len(expected)
        if not expected and not timed_out:
            clean += 1
            flagged += extra > 0
    result = dict(reviews=len(rows), completed=len(rows) - timeouts, timeouts=timeouts,
                  matched=tp, missed=total - tp, false_positives=fp,
                  precision=ratio(tp, tp + fp), recall=ratio(tp, total),
                  clean_reviews=clean, clean_false_positive_rate=ratio(flagged, clean),
                  severity_accuracy=ratio(severity, tp), evidence_rate=ratio(evidence, tp))
    for unit in USAGE:
        costs = [row[unit] for row in rows.values()]
        for cost in costs:
            if cost is not None and (type(cost) not in (int, float)
                                     or not math.isfinite(cost) or cost < 0):
                raise ValueError(f"Invalid {unit} measurement.")
        result[f"{unit}_per_match"] = None if None in costs else ratio(sum(costs), tp)
    return result


def score(out):
    manifest = load(out / "manifest.json")
    grades = load(out / "grading" / "grades.json")
    answers = load(out / "grading" / "answers.json")
    if not answers:
        raise ValueError("Missing answer key.")
    if manifest.keys() != grades.keys():
        raise ValueError("Review IDs differ between grades and manifest.")
    jobs = [(v["case"], v["variant"], v["repeat"]) for v in manifest.values()]
    repeats, remainder = divmod(len(jobs), len(answers) * len(PROMPTS))
    if not repeats or remainder or sorted(jobs) != sorted(schedule(answers, repeats)):
        raise ValueError("Each case needs one review per variant and repeat.")
    scores = {}
    for variant in PROMPTS:
        rows = {k: v for k, v in manifest.items() if v["variant"] == variant}
        scores[variant] = summarize(rows, grades, answers)
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    create = commands.add_parser("prepare", help="Create new review packets.")
    create.add_argument("--split", choices=["dev", "paired", "holdout"], default="dev")
    create.add_argument("--repeats", type=int, default=1)
    create.add_argument("--baseline-rev", default=ORIGINAL,
                        help="Git revision supplying the baseline skill and playbook.")
    create.add_argument("directory", type=Path)
    commands.add_parser("score", help="Score all grades.").add_argument("directory", type=Path)
    options = cli.parse_args()
    try:
        directory = options.directory.resolve()
        if options.command == "prepare":
            prepare(directory, options.split, options.repeats, options.baseline_rev)
        else:
            score(directory)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        cli.error(str(error))
