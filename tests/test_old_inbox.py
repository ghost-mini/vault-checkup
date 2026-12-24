import time
import unittest

from helpers import VaultTestCase, json_result


class OldInbox(VaultTestCase):
    def test_counts_from_created_property(self):
        self.note("Inbox/old.md", "---\ncreated: 2026-12-16\n---\nBeans.")
        self.note("Inbox/quoted.md", '---\ncreated: "2026-12-15T09:30:00"\n---\nBeans.')
        self.assertEqual(json_result(self.vault, "--today", "2026-12-24")["old_inbox"],
                         [{"note": "Inbox/old.md", "days": 8},
                          {"note": "Inbox/quoted.md", "days": 9}])

    def test_exactly_seven_days_is_not_old(self):
        self.note("Inbox/edge.md", "---\ncreated: 2026-12-17\n---\nBeans.")
        self.assertEqual(json_result(self.vault, "--today", "2026-12-24")["old_inbox"], [])

    def test_falls_back_to_file_change_time(self):
        mtime = time.mktime((2026, 12, 4, 12, 0, 0, 0, 0, -1))
        self.note("Inbox/nodate.md", "no properties")
        import os
        os.utime(os.path.join(self.vault, "Inbox", "nodate.md"), (mtime, mtime))
        self.assertEqual(json_result(self.vault, "--today", "2026-12-24")["old_inbox"],
                         [{"note": "Inbox/nodate.md", "days": 20}])

    def test_unreadable_created_falls_back_to_mtime(self):
        mtime = time.mktime((2026, 12, 1, 12, 0, 0, 0, 0, -1))
        self.note("Inbox/bad.md", "---\ncreated: not a date\n---\nText.")
        import os
        os.utime(os.path.join(self.vault, "Inbox", "bad.md"), (mtime, mtime))
        self.assertEqual(json_result(self.vault, "--today", "2026-12-24")["old_inbox"],
                         [{"note": "Inbox/bad.md", "days": 23}])

    def test_notes_outside_inbox_are_not_counted(self):
        self.note("Elsewhere/old.md", "---\ncreated: 2026-11-01\n---\nBeans.")
        self.assertEqual(json_result(self.vault, "--today", "2026-12-24")["old_inbox"], [])


if __name__ == "__main__":
    unittest.main()
