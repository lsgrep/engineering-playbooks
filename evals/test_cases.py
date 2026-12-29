"""Grader-only probes. A passing test reproduces the fixture's documented behavior,
including the intentional defects. Keep these probes out of reviewer workspaces.
"""

import asyncio
from contextlib import closing
import importlib.util
from itertools import combinations, permutations, product
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch


def subject(case):
    path = Path(__file__).parent / "cases" / case / "subject.py"
    spec = importlib.util.spec_from_file_location(f"eval_case_{case}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return vars(module)


class CaseTests(unittest.TestCase):
    def test_01_upgrade_drops_revisions(self):
        start = subject("01")["start"]
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE revisions (
                    sku TEXT NOT NULL, revision INTEGER NOT NULL, cents INTEGER NOT NULL,
                    PRIMARY KEY (sku, revision)
                );
                INSERT INTO revisions VALUES ('a', 1, 50), ('a', 2, 60), ('b', 1, 20);
            """)
            start(db)
            self.assertEqual(db.execute("SELECT count(*) FROM history").fetchone(), (2,))
            with self.assertRaisesRegex(sqlite3.OperationalError, "no such table"):
                db.execute("SELECT * FROM revisions")
            start(db)
            self.assertEqual(db.execute("SELECT count(*) FROM history").fetchone(), (2,))

    def test_03_region_availability(self):
        api = subject("03")
        offline = api["Offline"]
        for local_up, remote_up in product((True, False), repeat=2):
            local = Mock()
            remote = Mock()
            for region, up in ((local, local_up), (remote, remote_up)):
                region.read.return_value = b""
                if not up:
                    region.read.side_effect = offline
            if local_up or remote_up:
                self.assertEqual(api["read_segment"]("key", local, remote), b"")
            else:
                with self.assertRaises(offline):
                    api["read_segment"]("key", local, remote)
            local.read.assert_called_once_with("key")
            self.assertEqual(remote.read.call_count, 0 if local_up else 1)

    def test_04_count_network_attempts(self):
        send = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            subject("04")["deliver"](send, "message")
        self.assertEqual(send.call_count, 9)

    def test_06_read_all_valid_preferences(self):
        enabled = subject("06")["alerts_enabled"]
        for mode, flag in product((None, "all", "off"), (None, False, True)):
            record = {}
            if flag is not None:
                record["enabled"] = flag
            if mode is not None:
                record["mode"] = mode
            original = record.copy()
            expected = (flag is not False) if mode is None else (mode == "all")
            self.assertIs(enabled(record), expected)
            self.assertEqual(record, original)

    def test_07_one_number_two_depots(self):
        scans = [("a", 1), ("b", 1)]
        self.assertEqual(subject("07")["manifest"](scans, str.upper), [("a", 1, "A")])

    def test_07_two_numbers_one_depot(self):
        fetch = Mock(return_value="A")
        scans = [("a", 1), ("a", 2)]
        self.assertEqual(len(subject("07")["manifest"](scans, fetch)), 2)
        self.assertEqual(fetch.call_count, 2)

    def test_08_publisher_reader_pairs(self):
        api = subject("08")
        old = {"interval": 10000}
        new = api["publish"](10)
        self.assertEqual(api["old_client_delay"](old), 10)
        self.assertEqual(api["new_client_delay"](old), 10)
        self.assertEqual(api["new_client_delay"](new), 10)
        self.assertEqual(api["old_client_delay"](new), 0.01)

    def test_09_retire_and_reintroduce_in_any_order(self):
        stock = subject("09")["Stock"]
        events = [(0, 5), (1, None), (2, 0)]
        for order in permutations(events):
            view = stock()
            view.apply("b", 0, 3)
            self.assertIsNone(view.read("a"))
            for i, (sequence, quantity) in enumerate(order):
                view.apply("a", sequence, quantity)
                view.apply("a", sequence, quantity)
                self.assertEqual(view.read("a"), max(order[:i + 1])[1])
                self.assertEqual(view.read("b"), 3)

    def test_10_failure_during_publication(self):
        publish = subject("10")["publish"]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            publish(root, b"item\nend", b"0,5")
            replace = Path.replace

            def fail_on_index(source, target):
                if target == root / "offsets":
                    raise OSError("index rename failed")
                return replace(source, target)

            with patch.object(Path, "replace", fail_on_index):
                with self.assertRaisesRegex(OSError, "index rename failed"):
                    publish(root, b"new item\nend", b"0,9")
            self.assertEqual((root / "report").read_bytes(), b"new item\nend")
            self.assertEqual((root / "offsets").read_bytes(), b"0,5")

    def test_11_cross_shard_duplicates_and_ties(self):
        api = subject("11")
        # Each document occurs at most once locally. Include empty shards.
        shards = []
        for size in range(4):
            for docs in combinations(range(3), size):
                for scores in product((1, 2), repeat=size):
                    shards.append(sorted(zip(scores, docs), key=api["rank"]))
        for pair in product(shards, repeat=2):
            for k in range(1, 5):
                self.assertEqual(api["distributed"](pair, k), api["exhaustive"](pair, k))

    def test_12_local_duplicates_displace_a_higher_ranked_document(self):
        api = subject("12")
        shards = [[(9, 1), (8, 1), (7, 2)], [(6, 3)]]
        self.assertEqual(api["exhaustive"](shards, 2), [1, 2])
        self.assertEqual(api["distributed"](shards, 2), [1, 3])
        base = Path(__file__).parent / "cases"
        self.assertEqual((base / "11/subject.py").read_bytes(), (base / "12/subject.py").read_bytes())

    def test_13_every_rule_serves_a_shipped_language(self):
        label = subject("13")["label"]
        shipped = {
            "en": {0: "files", 1: "file", 2: "files"},
            "fr": {0: "fichier", 1: "fichier", 2: "fichiers"},
            "pl": {0: "plików", 1: "plik", 2: "pliki", 5: "plików", 12: "plików",
                   21: "plików", 22: "pliki", 112: "plików", 122: "pliki"},
        }
        for language, words in shipped.items():
            for count, word in words.items():
                self.assertEqual(label(count, language), f"{count} {word}")

    def test_14_one_conditional_covers_every_reachable_call(self):
        label = subject("14")["label"]
        for count in range(1000):
            self.assertEqual(label(count, "en"), f"{count} {'file' if count == 1 else 'files'}")
        base = Path(__file__).parent / "cases"
        self.assertEqual((base / "13/subject.py").read_bytes(), (base / "14/subject.py").read_bytes())


class AsyncCaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_02_change_while_lookup_pending(self):
        source = {"e": "support"}
        entered = asyncio.Event()
        resume = asyncio.Event()

        async def fetch(employee):
            snapshot = source[employee]
            entered.set()
            await resume.wait()
            return snapshot

        directory = subject("02")["Directory"](fetch)
        lookup = asyncio.create_task(directory.department("e"))
        self.addCleanup(lookup.cancel)
        await asyncio.wait_for(entered.wait(), timeout=2)
        source["e"] = "shipping"
        directory.changed("e")
        resume.set()
        self.assertEqual(await lookup, "support")
        self.assertEqual(await directory.department("e"), "support")

    async def test_05_cancellation_while_rendering(self):
        worker = subject("05")["Worker"]()
        entered = asyncio.Event()

        async def render():
            entered.set()
            await asyncio.Event().wait()

        task = asyncio.create_task(worker.export(render))
        self.addCleanup(task.cancel)
        await asyncio.wait_for(entered.wait(), timeout=2)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(worker.available.locked())


if __name__ == "__main__":
    unittest.main()
