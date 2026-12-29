"""Run from the repository root with python3 examples/test_decisions.py -v."""

import sqlite3
import unittest
from contextlib import closing

# Both versions add the replacement table. The original also did this cleanup.
UPGRADE = "CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY);"
WITH_CLEANUP = UPGRADE + """
    DROP TABLE IF EXISTS revisions;
    DROP TABLE IF EXISTS approvals;
    DROP TABLE IF EXISTS reports;
"""


def seed(db, approved, foreign_keys="ON"):
    db.executescript(f"""
        PRAGMA foreign_keys = {foreign_keys};
        CREATE TABLE revisions (id INTEGER PRIMARY KEY);
        CREATE TABLE approvals (revision INTEGER REFERENCES revisions(id));
        CREATE TABLE reports (id INTEGER PRIMARY KEY, body TEXT);
        INSERT INTO revisions VALUES (7);
        INSERT INTO reports VALUES (4, 'draft'), (1, 'draft');
    """)
    if approved:
        db.execute("INSERT INTO approvals VALUES (7)")


class Migration(unittest.TestCase):
    def test_approved_revision_blocks_cleanup(self):
        with closing(sqlite3.connect(":memory:")) as db:
            seed(db, approved=True)
            with self.assertRaisesRegex(sqlite3.IntegrityError, "FOREIGN KEY"):
                db.executescript(WITH_CLEANUP)

    def test_reports_disappear_unless_a_foreign_key_blocks_cleanup(self):
        for approved, foreign_keys in ((False, "ON"), (True, "OFF")):
            with self.subTest(approved=approved), closing(sqlite3.connect(":memory:")) as db:
                seed(db, approved, foreign_keys)
                db.executescript(WITH_CLEANUP)
                with self.assertRaisesRegex(sqlite3.OperationalError, "no such table"):
                    db.execute("SELECT body FROM reports")

    def test_upgrade_without_cleanup_preserves_history(self):
        for approved, foreign_keys in ((False, "ON"), (True, "ON"), (True, "OFF")):
            with self.subTest(approved=approved), closing(sqlite3.connect(":memory:")) as db:
                seed(db, approved, foreign_keys)
                for _ in range(2):
                    db.executescript(UPGRADE)
                    self.assertEqual(list(db.execute("PRAGMA foreign_key_check")), [])
                    self.assertEqual(list(db.execute("SELECT revision FROM approvals")),
                                     [(7,)] if approved else [])
                    self.assertEqual(list(db.execute("SELECT * FROM reports ORDER BY id")),
                                     [(1, "draft"), (4, "draft")])


class Simplification(unittest.TestCase):
    def test_distinct_is_redundant_only_on_the_key(self):
        with closing(sqlite3.connect(":memory:")) as db:
            seed(db, approved=False)
            before = list(db.execute("SELECT DISTINCT id FROM reports ORDER BY id"))
            after = list(db.execute("SELECT id FROM reports ORDER BY id"))
            self.assertEqual(before, after)
            self.assertNotEqual(list(db.execute("SELECT DISTINCT body FROM reports")),
                                list(db.execute("SELECT body FROM reports")))


def passed(exit_code, log):
    return exit_code == 0


class AgentGate(unittest.TestCase):
    def test_rejects_misleading_logs(self):
        def matches_contract(gate):
            return [gate(0, ""), gate(1, "PASS"), gate(-9, "PASS")] == [True, False, False]

        self.assertTrue(matches_contract(passed))
        self.assertFalse(matches_contract(lambda code, log: "PASS" in log))


class FeeRule:
    def __init__(self, minimum, rate, fallback=0):
        self.minimum, self.rate, self.fallback = minimum, rate, fallback

    def matches(self, cents):
        return cents >= self.minimum

    def compute(self, cents):
        return (cents * self.rate) // 100


class GeneratedFeeEngine:
    def __init__(self, rules=None):
        self.rules = rules or [FeeRule(10_000, 5), FeeRule(0, 10)]

    def quote(self, cents):
        try:
            for rule in self.rules:
                if rule.matches(cents):
                    return rule.compute(cents)
            return 0
        except Exception:
            return 0


def fee_cents(cents):
    if type(cents) is not int or cents < 0:
        raise ValueError("cents must be a nonnegative int")
    return (cents * (5 if cents >= 10_000 else 10)) // 100


class GeneratedBloat(unittest.TestCase):
    def test_compact_function_matches_valid_tiers_and_rejects_bad_inputs(self):
        engine = GeneratedFeeEngine()
        for valid in (0, 99, 100, 9_999, 10_000, 25_000):
            self.assertEqual(engine.quote(valid), fee_cents(valid))
        for bad in (-500, None, "10000", True):
            self.assertEqual(engine.quote(bad), 0)
            with self.assertRaises(ValueError):
                fee_cents(bad)


if __name__ == "__main__":
    unittest.main()
