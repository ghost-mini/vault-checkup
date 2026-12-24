import os
import unittest

from helpers import VaultTestCase, json_result


class MissingProperties(VaultTestCase):
    def test_all_three_missing_when_no_properties(self):
        self.note("Plain.md", "Just text, no frontmatter at all.")
        self.note("Unclosed.md", "---\ntype: note\nstatus: ok\n")
        got = {m["note"]: m["missing"] for m in json_result(self.vault)["missing_properties"]}
        self.assertEqual(got, {"Plain.md": ["type", "status", "tags"],
                               "Unclosed.md": ["type", "status", "tags"]})

    def test_empty_values_count_as_missing(self):
        self.note("Empty.md", '---\ntype: ""\nstatus:\ntags: []\ncreated: 2026-12-01\n---\nhi')
        self.assertEqual([m["missing"] for m in json_result(self.vault)["missing_properties"]],
                         [["type", "status", "tags"]])

    def test_tags_on_one_line_or_below(self):
        self.note("One.md", "---\ntype: note\nstatus: ok\ntags: [a, b]\n---\nhi")
        self.note("List.md", "---\ntype: note\nstatus: ok\ntags:\n  - a\ncreated: 2026-12-01\n---\nhi")
        self.note("Flush.md", "---\ntype: note\nstatus: ok\ntags:\n- a\n---\nhi")
        self.assertEqual(json_result(self.vault)["missing_properties"], [])

    def test_missing_listed_in_order(self):
        self.note("Half.md", "---\nstatus: ok\n---\nhi")
        self.assertEqual([m["missing"] for m in json_result(self.vault)["missing_properties"]],
                         [["type", "tags"]])

    def test_list_is_sorted_by_note(self):
        self.note("Zebra.md", "plain")
        self.note("Apple.md", "plain")
        got = [m["note"] for m in json_result(self.vault)["missing_properties"]]
        self.assertEqual(got, sorted(got))

    def test_byte_order_mark_does_not_hide_properties(self):
        path = os.path.join(self.vault, "Bom.md")
        with open(path, "w", encoding="utf-8-sig") as f:
            f.write("---\ntype: capture\nstatus: inbox\ntags: [x]\n---\nhi")
        self.assertEqual(json_result(self.vault)["missing_properties"], [])


if __name__ == "__main__":
    unittest.main()
