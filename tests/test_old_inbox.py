import json, os, subprocess, sys, tempfile, shutil, time, unittest
from datetime import date

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault_checkup.py")


def result(vault, today="2026-12-24"):
    r = subprocess.run([sys.executable, SCRIPT, vault, "--json", "--today", today],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert r.returncode == 0, r.stderr.decode()
    return json.loads(r.stdout.decode())


class OldInbox(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.vault = os.path.join(self.dir, "v")
        os.makedirs(os.path.join(self.vault, "Inbox"))

    def note(self, rel, text, mtime=None):
        path = os.path.join(self.vault, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        if mtime:
            os.utime(path, (mtime, mtime))

    def test_counts_from_created_property(self):
        self.note("Inbox/old.md", "---\ncreated: 2026-12-16\n---\nBeans.")
        self.note("Inbox/quoted.md", '---\ncreated: "2026-12-15T09:30:00"\n---\nBeans.')
        self.assertEqual(result(self.vault)["old_inbox"],
                         [{"note": "Inbox/old.md", "days": 8},
                          {"note": "Inbox/quoted.md", "days": 9}])

    def test_exactly_seven_days_is_not_old(self):
        self.note("Inbox/edge.md", "---\ncreated: 2026-12-17\n---\nBeans.")
        self.assertEqual(result(self.vault)["old_inbox"], [])

    def test_falls_back_to_file_change_time(self):
        mtime = time.mktime((2026, 12, 4, 12, 0, 0, 0, 0, -1))
        self.note("Inbox/nodate.md", "no properties", mtime)
        self.assertEqual(result(self.vault)["old_inbox"], [{"note": "Inbox/nodate.md", "days": 20}])

    def test_unreadable_created_falls_back_to_mtime(self):
        mtime = time.mktime((2026, 12, 1, 12, 0, 0, 0, 0, -1))
        self.note("Inbox/bad.md", "---\ncreated: not a date\n---\nText.", mtime)
        self.assertEqual(result(self.vault)["old_inbox"], [{"note": "Inbox/bad.md", "days": 23}])

    def test_notes_outside_inbox_are_not_counted(self):
        self.note("Elsewhere/old.md", "---\ncreated: 2026-11-01\n---\nBeans.")
        self.assertEqual(result(self.vault)["old_inbox"], [])


if __name__ == "__main__":
    unittest.main()