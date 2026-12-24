"""Shared helpers for our own tests. Not a test file; unittest discovery ignores it."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vault_checkup.py")


def run(vault, *args):
    """Run the script on a vault and return the CompletedProcess."""
    return subprocess.run([sys.executable, SCRIPT, vault] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def json_result(vault, *args):
    """Run the script with --json and return the parsed result, failing on a bad exit."""
    r = run(vault, "--json", *args)
    assert r.returncode == 0, r.stderr.decode()
    return json.loads(r.stdout.decode())


class VaultTestCase(unittest.TestCase):
    """A test case with a fresh, empty vault in a temp folder."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.vault = os.path.join(self.dir, "v")
        os.makedirs(self.vault)

    def note(self, rel, text):
        """Write a note in the vault, making parent folders as needed."""
        path = os.path.join(self.vault, rel)
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
