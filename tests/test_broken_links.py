import unittest

from helpers import VaultTestCase, json_result


class BrokenLinks(VaultTestCase):
    def test_resolves_name_path_case_and_suffix(self):
        self.note("Home.md", "See [[Desk lamps]], [[research/desk lamps.md]], [[DESK LAMPS#Warm]] and [[Research/Desk lamps]].")
        self.note("Research/Desk lamps.md", "Real note.")
        self.assertEqual(json_result(self.vault)["broken_links"], [])

    def test_broken_target_reported_once_per_note(self):
        self.note("Home.md", "A [[Ghost]], a [[Ghost|shown]], and [[Ghost#part]].")
        self.assertEqual(json_result(self.vault)["broken_links"],
                         [{"note": "Home.md", "link": "Ghost"}])

    def test_internal_heading_link_never_broken(self):
        self.note("Home.md", "See [[#Budget]] and ![[photo.png]].")
        self.note("photo.png", "not text")
        self.assertEqual(json_result(self.vault)["broken_links"], [])

    def test_links_in_code_are_ignored(self):
        self.note("Home.md", "`[[Code link]]`\n\n```\n[[Fenced link]]\n```\n\n~~~\n[[Tilde link]]\n~~~\n\n[[Real]]")
        self.note("Real.md", "here")
        self.assertEqual(json_result(self.vault)["broken_links"], [])

    def test_escaped_pipe_in_tables(self):
        self.note("Home.md", "| [[Desk lamps\\|lamps]] |\n\n[[Ghost\\|gone]]")
        self.note("Research/Desk lamps.md", "x")
        self.assertEqual(json_result(self.vault)["broken_links"], [{"note": "Home.md", "link": "Ghost"}])

    def test_accented_names_match_after_nfc_normalization(self):
        # the same name written in two Unicode forms: composed and decomposed
        self.note("Caf\u00e9 menu.md", "Real note.")
        self.note("Home.md", "See [[Cafe\u0301 menu]] and [[caf\u00e9 menu]].")
        self.assertEqual(json_result(self.vault)["broken_links"], [])

    def test_leading_slash_counts_from_the_top_of_the_vault(self):
        self.note("Research/Desk lamps.md", "Real note.")
        self.note("photo.png", "x")
        self.note("Home.md", "See [[/Research/Desk lamps]] and [[/photo.png]].")
        self.assertEqual(json_result(self.vault)["broken_links"], [])

    def test_leading_slash_to_a_missing_note_is_broken(self):
        self.note("Home.md", "See [[/Ghost]].")
        self.assertEqual(json_result(self.vault)["broken_links"],
                         [{"note": "Home.md", "link": "/Ghost"}])

    def test_stray_backticks_on_other_lines_do_not_hide_links(self):
        self.note("Home.md", "A stray ` tick here.\n\nSee [[Ghost]].\n\nAnother ` tick.")
        self.assertEqual(json_result(self.vault)["broken_links"],
                         [{"note": "Home.md", "link": "Ghost"}])


if __name__ == "__main__":
    unittest.main()
