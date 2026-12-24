import json
import os
import unittest

from helpers import VaultTestCase, run


class CommandLine(VaultTestCase):
    def test_not_a_folder_exits_2_with_a_message(self):
        r = run(os.path.join(self.dir, "nowhere"))
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.decode().strip())
        self.assertFalse(r.stdout.decode().strip())

    def test_json_has_sorted_lists_for_an_empty_vault(self):
        r = run(self.vault, "--json")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        self.assertEqual(json.loads(r.stdout.decode()),
                         {"broken_links": [], "missing_properties": [],
                          "possible_duplicates": [], "old_inbox": []})

    def test_friendly_report_names_each_check(self):
        self.note("Inbox.md", "See [[Ghost]].")
        self.note("Inbox/old.md", "---\ncreated: 2026-12-01\n---\nText.")
        r = run(self.vault, "--today", "2026-12-24")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        text = r.stdout.decode()
        for expected in ("Broken links", "Missing properties", "Possible duplicates",
                         "Old Inbox", "Ghost", "Inbox/old.md", "23 days"):
            self.assertIn(expected, text)
        self.assertIn("Found nothing", text)  # one check found nothing

    def test_bad_today_exits_2_with_a_message(self):
        r = run(self.vault, "--json", "--today", "not a date")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--today", r.stderr.decode())
        self.assertFalse(r.stdout.decode().strip())

    def test_missing_today_value_exits_2(self):
        r = run(self.vault, "--json", "--today")
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.decode().strip())


if __name__ == "__main__":
    unittest.main()
