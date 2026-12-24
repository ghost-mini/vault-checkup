import json, os, subprocess, sys, tempfile, shutil, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault_checkup.py")


def run(vault, *args):
    return subprocess.run([sys.executable, SCRIPT, vault] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.vault = os.path.join(self.dir, "v")
        os.makedirs(self.vault)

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
        with open(os.path.join(self.vault, "Inbox.md"), "w") as f:
            f.write("See [[Ghost]].")
        os.makedirs(os.path.join(self.vault, "Inbox"))
        with open(os.path.join(self.vault, "Inbox", "old.md"), "w") as f:
            f.write("---\ncreated: 2026-12-01\n---\nText.")
        r = run(self.vault, "--today", "2026-12-24")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        text = r.stdout.decode()
        for expected in ("Broken links", "Missing properties", "Possible duplicates",
                         "Old Inbox", "Ghost", "Inbox/old.md", "23 days"):
            self.assertIn(expected, text)
        self.assertIn("Found nothing", text)  # one check found nothing

    def test_bad_today_falls_back_to_real_date_and_still_runs(self):
        r = run(self.vault, "--json", "--today", "not a date")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        self.assertEqual(json.loads(r.stdout.decode()),
                         {"broken_links": [], "missing_properties": [],
                          "possible_duplicates": [], "old_inbox": []})


if __name__ == "__main__":
    unittest.main()