import json, os, subprocess, sys, tempfile, shutil, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault_checkup.py")


def result(vault):
    r = subprocess.run([sys.executable, SCRIPT, vault, "--json", "--today", "2026-12-24"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert r.returncode == 0, r.stderr.decode()
    return json.loads(r.stdout.decode())


class MissingProperties(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.vault = os.path.join(self.dir, "v")
        os.makedirs(self.vault)

    def note(self, rel, text):
        with open(os.path.join(self.vault, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def test_all_three_missing_when_no_properties(self):
        self.note("Plain.md", "Just text, no frontmatter at all.")
        self.note("Unclosed.md", "---\ntype: note\nstatus: ok\n")
        got = {m["note"]: m["missing"] for m in result(self.vault)["missing_properties"]}
        self.assertEqual(got, {"Plain.md": ["type", "status", "tags"],
                               "Unclosed.md": ["type", "status", "tags"]})

    def test_empty_values_count_as_missing(self):
        self.note("Empty.md", '---\ntype: ""\nstatus:\ntags: []\ncreated: 2026-12-01\n---\nhi')
        self.assertEqual([m["missing"] for m in result(self.vault)["missing_properties"]],
                         [["type", "status", "tags"]])

    def test_tags_on_one_line_or_below(self):
        self.note("One.md", "---\ntype: note\nstatus: ok\ntags: [a, b]\n---\nhi")
        self.note("List.md", "---\ntype: note\nstatus: ok\ntags:\n  - a\ncreated: 2026-12-01\n---\nhi")
        self.note("Flush.md", "---\ntype: note\nstatus: ok\ntags:\n- a\n---\nhi")
        self.assertEqual(result(self.vault)["missing_properties"], [])

    def test_missing_listed_in_order(self):
        self.note("Half.md", "---\nstatus: ok\n---\nhi")
        self.assertEqual([m["missing"] for m in result(self.vault)["missing_properties"]],
                         [["type", "tags"]])


if __name__ == "__main__":
    unittest.main()