import json, os, subprocess, sys, tempfile, shutil, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault_checkup.py")


def result(vault):
    r = subprocess.run([sys.executable, SCRIPT, vault, "--json", "--today", "2026-12-24"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert r.returncode == 0, r.stderr.decode()
    return json.loads(r.stdout.decode())


BODY = "This is the very same long text used in more than one note here."


class PossibleDuplicates(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.vault = os.path.join(self.dir, "v")
        os.makedirs(self.vault)

    def note(self, rel, body):
        os.makedirs(os.path.dirname(os.path.join(self.vault, rel)), exist_ok=True)
        with open(os.path.join(self.vault, rel), "w", encoding="utf-8") as f:
            f.write(body)

    def test_same_name_differing_case_punctuation_and_copy_number(self):
        self.note("Trip plan.md", BODY + " one")
        self.note("Projects/trip-plan.md", BODY + " two")
        self.note("Projects/trip-plan 2.md", BODY + " three")
        self.assertEqual(result(self.vault)["possible_duplicates"],
                         [["Projects/trip-plan 2.md", "Projects/trip-plan.md", "Trip plan.md"]])

    def test_numeric_names_keep_their_number(self):
        self.note("Daily/2026-12-21.md", BODY + " one")
        self.note("Daily/2026-12-22.md", BODY + " two")
        self.assertEqual(result(self.vault)["possible_duplicates"], [])

    def test_same_body_groups_two(self):
        self.note("A.md", BODY)
        self.note("B/other.md", BODY.lower().replace(" ", "   "))
        self.assertEqual(result(self.vault)["possible_duplicates"], [["A.md", "B/other.md"]])

    def test_transitive_group_of_three(self):
        self.note("A.md", BODY + " aa")
        self.note("B.md", BODY + " aa")
        self.note("Sub/B.md", "different text entirely")
        self.assertEqual(result(self.vault)["possible_duplicates"],
                         [["A.md", "B.md", "Sub/B.md"]])

    def test_short_body_not_matched(self):
        self.note("A.md", "too short")
        self.note("B.md", "too short")
        self.assertEqual(result(self.vault)["possible_duplicates"], [])


if __name__ == "__main__":
    unittest.main()