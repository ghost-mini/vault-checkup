"""Parker's side of the tests: the script must get these right. The coding agent can't change this folder."""
import json, os, shutil, subprocess, sys, tempfile, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "vault_checkup.py")


def checkup(vault, *args):
    return subprocess.run([sys.executable, SCRIPT, vault, "--today", "2026-12-24"] + list(args), stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)


def contents(vault):
    found = {}
    for base, dirs, files in os.walk(vault):
        for name in dirs + files:
            path = os.path.join(base, name)
            data = None
            if os.path.isfile(path):
                with open(path, "rb") as f:
                    data = f.read()
            found[path] = (data, os.stat(path).st_mtime_ns)
    return found


class Acceptance(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.vault = os.path.join(self.folder, "vault")
        shutil.copytree(os.path.join(HERE, "vault"), self.vault)
        twenty_days = time.mktime((2026, 12, 4, 12, 0, 0, 0, 0, -1))
        os.utime(os.path.join(self.vault, "Inbox", "No date.md"), (twenty_days, twenty_days))

    def result(self):
        r = checkup(self.vault, "--json")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        return json.loads(r.stdout.decode("utf-8"))

    def test_only_the_four_lists(self):
        self.assertEqual(sorted(self.result()), ["broken_links", "missing_properties", "old_inbox", "possible_duplicates"])

    def test_broken_links(self):
        self.assertEqual(self.result()["broken_links"], [
            {"note": "Home.md", "link": "Paint colors"},
            {"note": "Projects/Garden shed/Plan.md", "link": "Timber prices"},
            {"note": "Research/Desk lamps.md", "link": "Bulb guide"},
            {"note": "Research/Desk lamps.md", "link": "Lamp shops"}])

    def test_missing_properties(self):
        self.assertEqual(self.result()["missing_properties"], [
            {"note": "Research/Empty values.md", "missing": ["type", "status", "tags"]},
            {"note": "Research/No properties.md", "missing": ["type", "status", "tags"]}])

    def test_possible_duplicates(self):
        self.assertEqual(self.result()["possible_duplicates"], [
            ["Inbox/Beans.md", "Research/Slow cooking.md"],
            ["Inbox/Trip plan.md", "Projects/trip-plan 2.md"]])

    def test_old_inbox(self):
        self.assertEqual(self.result()["old_inbox"], [
            {"note": "Inbox/Beans.md", "days": 8},
            {"note": "Inbox/Clips/Old clip.md", "days": 30},
            {"note": "Inbox/No date.md", "days": 20},
            {"note": "Inbox/Short two.md", "days": 9}])

    def test_never_changes_the_vault(self):
        before = contents(self.vault)
        checkup(self.vault)
        checkup(self.vault, "--json")
        self.assertEqual(contents(self.vault), before)

    def test_report_for_people(self):
        r = checkup(self.vault)
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        text = r.stdout.decode("utf-8")
        for expected in ("Timber prices", "Research/No properties.md", "Inbox/Clips/Old clip.md", "Projects/trip-plan 2.md"):
            self.assertIn(expected, text)

    def test_empty_vault(self):
        empty = os.path.join(self.folder, "empty")
        os.mkdir(empty)
        self.assertEqual(json.loads(checkup(empty, "--json").stdout.decode()),
                         {"broken_links": [], "missing_properties": [], "possible_duplicates": [], "old_inbox": []})

    def test_not_a_folder(self):
        r = checkup(os.path.join(self.folder, "nowhere"))
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.strip())

    def test_strange_files(self):
        with open(os.path.join(self.vault, "Inbox", "Bad bytes.md"), "wb") as f:
            f.write(b"---\ntype: capture\nstatus: inbox\ntags: [x]\ncreated: not a date\n---\n\xff\xfe broken \x80 text")
        with open(os.path.join(self.vault, "Inbox", "Never closed.md"), "w") as f:
            f.write("---\ntype: capture\nstatus: inbox\n")
        os.symlink("/", os.path.join(self.vault, "Everything"))
        missing = {m["note"]: m["missing"] for m in self.result()["missing_properties"]}
        self.assertNotIn("Inbox/Bad bytes.md", missing)
        self.assertEqual(missing["Inbox/Never closed.md"], ["type", "status", "tags"])


if __name__ == "__main__":
    unittest.main()
