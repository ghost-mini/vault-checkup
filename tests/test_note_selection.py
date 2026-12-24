import json, os, subprocess, sys, tempfile, shutil, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault_checkup.py")


def result(vault):
    r = subprocess.run([sys.executable, SCRIPT, vault, "--json"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert r.returncode == 0, r.stderr.decode()
    return json.loads(r.stdout.decode())


class NoteSelection(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.vault = os.path.join(self.dir, "v")
        os.makedirs(self.vault)

    def note(self, rel, text):
        path = os.path.join(self.vault, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_skipped_folders_are_targets_but_not_checked(self):
        self.note("Templates/Daily.md", "[[Ghost in template]]")
        self.note("Logs/one.md", "[[Ghost in log]]")
        self.note(".hidden/one.md", "[[Ghost in hidden]]")
        self.note("Templates/sub/deep.md", "[[Ghost deep]]")
        got = {m["note"] for m in result(self.vault)["missing_properties"]}
        self.assertEqual(got, set())

    def test_links_to_skipped_folders_are_not_broken(self):
        self.note("Templates/Tpl.md", "x")
        self.note("Logs/log.md", "x")
        self.note("Home.md", "[[Tpl]] and [[log]] and [[Templates/Tpl]]")
        self.assertEqual(result(self.vault)["broken_links"], [])

    def test_link_to_symlinked_note_is_not_broken(self):
        with open(os.path.join(self.vault, "real.md"), "w") as f:
            f.write("real")
        os.symlink(os.path.join(self.vault, "real.md"), os.path.join(self.vault, "alias.md"))
        self.note("Home.md", "See [[alias]] and [[alias.md]].")
        self.assertEqual(result(self.vault)["broken_links"], [])

    def test_extension_case_and_symlink_files(self):
        self.note("upper.MD", "See [[Ghost upper]].")
        link = os.path.join(self.vault, "link.md")
        with open(os.path.join(self.vault, "real.md"), "w") as f:
            f.write("[[Ghost real]]")
        os.symlink(os.path.join(self.vault, "real.md"), link)
        got = {m["note"] for m in result(self.vault)["missing_properties"]}
        self.assertNotIn("link.md", got)
        broken = {b["note"] for b in result(self.vault)["broken_links"]}
        self.assertEqual(broken, {"real.md", "upper.MD"})


if __name__ == "__main__":
    unittest.main()