"""Exercise scoring on invented grades and validate the packet boundary."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import catalog

if __package__:
    from . import run
else:
    import run


class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.answers = {
            "a": {"findings": [{"id": "bug", "severity": "P1"}]},
            "b": {"findings": []},
        }
        self.rows = {}
        self.grades = {}
        for i in range(6):
            case = "a" if i % 2 == 0 else "b"
            self.rows[i] = {"case": case, "tokens": 100, "seconds": 3, "calls": None}
            self.grades[i] = {"case": case, "matches": {}, "false_positives": 0}

    def test_precision_recall_and_cost_include_all_reviews(self):
        self.grades[0]["matches"]["bug"] = {"severity": None, "evidence": False}
        self.grades[2]["matches"]["bug"] = {"severity": "P1", "evidence": True}
        self.grades[3]["false_positives"] = 2
        self.grades[4]["false_positives"] = 1
        self.rows[3]["seconds"] = None
        result = run.summarize(self.rows, self.grades, self.answers)
        self.assertEqual(result, {
            "reviews": 6, "completed": 6, "timeouts": 0, "matched": 2, "missed": 1, "false_positives": 3,
            "precision": 0.4, "recall": 0.6667,
            "clean_reviews": 3, "clean_false_positive_rate": 0.3333,
            "severity_accuracy": 0.5, "evidence_rate": 0.5,
            "tokens_per_match": 300, "seconds_per_match": None, "calls_per_match": None,
        })

    def test_no_findings_distinguishes_undefined_from_zero(self):
        result = run.summarize(self.rows, self.grades, self.answers)
        self.assertEqual(result["recall"], 0)
        self.assertIsNone(result["precision"])
        self.assertIsNone(result["severity_accuracy"])
        self.assertIsNone(result["tokens_per_match"])

    def test_timeouts_miss_defects_without_clearing_clean_cases(self):
        for grade in self.grades.values():
            grade["timed_out"] = True
        result = run.summarize(self.rows, self.grades, self.answers)
        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["timeouts"], 6)
        self.assertEqual(result["recall"], 0)
        self.assertEqual(result["clean_reviews"], 0)
        self.assertIsNone(result["clean_false_positive_rate"])

    def test_reject_bad_grades(self):
        for bad in [{"matches": None}, {"matches": {"unknown": {}}},
                    {"matches": {"bug": "P1"}}, {"matches": {"bug": {"severity": "P1"}}},
                    {"false_positives": -1}, {"case": "b"},
                    {"timed_out": True, "false_positives": 1}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run.summarize(self.rows, {0: {**self.grades[0], **bad}}, self.answers)


class PacketsTest(unittest.TestCase):
    def test_prepare_and_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)  # Existing empty directory (e.g. mktemp -d)
            cli = [sys.executable, run.__file__]
            subprocess.run([*cli, "prepare", out, "--repeats", "2"], check=True,
                           capture_output=True)
            trial = run.load(out / "trial.json")
            self.assertEqual(trial["split"], "dev")
            self.assertEqual(trial["repeats"], 2)
            self.assertEqual(trial["baseline_rev"], run.ORIGINAL)
            self.assertEqual(len(trial["revised_rev"]), 40)
            self.assertIsInstance(trial["revised_dirty"], bool)
            manifest = run.load(out / "manifest.json")
            grades_path = out / "grading" / "grades.json"
            grades = run.load(grades_path)
            cases = run.load(out / "grading" / "answers.json")
            self.assertTrue(all(a["split"] == "dev" for a in cases.values()))
            self.assertEqual(len(manifest), len(cases) * 4 * 2)
            for token, job in manifest.items():
                packet = out / "inputs" / token
                files = {"prompt.md", "task.md", "subject.py"}
                if job["variant"] in ("original", "revised"):
                    files.update(["SKILL.md", "playbook.md"])
                self.assertEqual({p.name for p in packet.iterdir()}, files)
                self.assertTrue(all(not p.is_symlink() for p in packet.iterdir()))
                if job["variant"] == "revised":
                    for md in packet.glob("*.md"):
                        stripped = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
                        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", stripped):
                            if target.startswith(("http://", "https://", "mailto:", "#")):
                                continue
                            resolved = (md.parent / target.split("#", 1)[0]).resolve()
                            self.assertTrue(resolved.exists() and packet.resolve() in resolved.parents,
                                            f"{md.name} links outside packet: {target}")
                self.assertEqual(set(grades[token]), {"case", "matches", "false_positives", "timed_out"})
                grades[token].update(matches={}, false_positives=0)
            score = [*cli, "score", out]
            self.assertNotEqual(subprocess.run(score, capture_output=True).returncode, 0)
            run.save(grades_path, grades)
            scores = json.loads(subprocess.check_output(score))
            self.assertEqual(set(scores), set(run.PROMPTS))
            for result in scores.values():
                self.assertEqual(result["reviews"], 2 * len(cases))
                self.assertEqual(result["recall"], 0)

    def test_splits_cover_all_cases_and_keys_are_consistent(self):
        answers = run.load(run.HERE / "answers.json")
        self.assertEqual(set(answers), {p.name for p in (run.HERE / "cases").iterdir() if p.is_dir()})
        self.assertEqual({v["split"] for v in answers.values()}, {"dev", "paired", "holdout"})
        for case, details in answers.items():
            with self.subTest(case=case):
                files = run.HERE / "cases" / case
                for name in ("task.md", "subject.py"):
                    self.assertTrue((files / name).read_text().strip())
                findings = details["findings"]
                self.assertEqual(len(findings), len({f["id"] for f in findings}))
                for finding in findings:
                    self.assertIn(finding["severity"], ("P0", "P1", "P2", "P3"))
                    self.assertTrue(finding["description"] and finding["evidence"])

    def test_prevent_writes_to_repo(self):
        with self.assertRaises(ValueError):
            run.prepare(run.ROOT / "trial", "dev", 1)

    def test_installer_refuses_non_symlink_destination(self):
        installer = run.ROOT / "scripts" / "install-skills.sh"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "skills"
            existing = target / "engineering-review-lenses"
            existing.mkdir(parents=True)
            marker = existing / "SKILL.md"
            marker.write_text("local copy", encoding="utf-8")
            result = subprocess.run([str(installer), str(target)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(marker.read_text(encoding="utf-8"), "local copy")
            self.assertFalse((existing / "engineering-review-lenses").exists())

    def test_installer_defaults_link_claude_codex_and_agy(self):
        installer = run.ROOT / "scripts" / "install-skills.sh"
        expected_src = (run.ROOT / "skills" / "engineering-review-lenses").resolve()
        expected_book = (run.ROOT / "playbooks" / "engineering-review-lenses.md").resolve()
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "HOME": tmp}
            subprocess.run([str(installer)], env=env, check=True, capture_output=True)
            for rel in (".claude/skills", ".codex/skills", ".gemini/config/skills"):
                dest = Path(tmp) / rel / "engineering-review-lenses"
                self.assertTrue(dest.is_symlink())
                self.assertEqual(dest.resolve(), expected_src)
                self.assertEqual((dest / "playbook.md").resolve(), expected_book)

    def test_catalog_handles_no_symlink_stub_and_rejects_drift(self):
        catalog.verify_playbook_link()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            book = root / "playbooks" / "engineering-review-lenses.md"
            skill = root / "skills" / "engineering-review-lenses"
            book.parent.mkdir(parents=True)
            skill.mkdir(parents=True)
            book.write_text("# Book\n\nBody\n", encoding="utf-8")
            stub = skill / "playbook.md"
            stub.write_text("../../playbooks/engineering-review-lenses.md", encoding="utf-8")
            catalog.verify_playbook_link(stub, book)
            stub.write_text("# Copied book\nSecond line\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                catalog.verify_playbook_link(stub, book)
        mutated = catalog.BOOK.read_text(encoding="utf-8").replace(
            "### Gray Failure *(Huang et al.)*", "### Silent Degradation *(Huang et al.)*"
        )
        sections, count = catalog.catalog(mutated)
        with self.assertRaises(ValueError):
            catalog.verify_references(mutated, sections, count)
