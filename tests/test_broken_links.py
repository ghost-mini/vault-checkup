import json, os, subprocess, sys, tempfile, shutil, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault_checkup.py")


def run(vault, *args):
    return subprocess.run([sys.executable, SCRIPT, vault] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class BrokenLinks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.vault = os.path.join(self.dir, "v")
        os.makedirs(os.path.join(self.vault, "Research"))

    def note(self, rel, text):
        path = os.path.join(self.vault, rel)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def result(self):
        r = run(self.vault, "--json", "--today", "2026-12-24")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        return json.loads(r.stdout.decode())

    def test_resolves_name_path_case_and_suffix(self):
        self.note("Home.md", "See [[Desk lamps]], [[research/desk lamps.md]], [[DESK LAMPS#Warm]] and [[Research/Desk lamps]].")
        self.note("Research/Desk lamps.md", "Real note.")
        self.assertEqual(self.result()["broken_links"], [])

    def test_broken_target_reported_once_per_note(self):
        self.note("Home.md", "A [[Ghost]], a [[Ghost|shown]], and [[Ghost#part]].")
        self.assertEqual(self.result()["broken_links"],
                         [{"note": "Home.md", "link": "Ghost"}])

    def test_internal_heading_link_never_broken(self):
        self.note("Home.md", "See [[#Budget]] and ![[photo.png]].")
        self.note("photo.png", "not text")
        self.assertEqual(self.result()["broken_links"], [])

    def test_links_in_code_are_ignored(self):
        self.note("Home.md", "`[[Code link]]`\n\n```\n[[Fenced link]]\n```\n\n~~~\n[[Tilde link]]\n~~~\n\n[[Real]]")
        self.note("Real.md", "here")
        self.assertEqual(self.result()["broken_links"], [])

    def test_escaped_pipe_in_tables(self):
        self.note("Home.md", "| [[Desk lamps\\|lamps]] |\n\n[[Ghost\\|gone]]")
        self.note("Research/Desk lamps.md", "x")
        self.assertEqual(self.result()["broken_links"], [{"note": "Home.md", "link": "Ghost"}])


if __name__ == "__main__":
    unittest.main()