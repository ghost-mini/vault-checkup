import unittest

from helpers import VaultTestCase, json_result

BODY = "This is the very same long text used in more than one note here."


class PossibleDuplicates(VaultTestCase):
    def test_same_name_differing_case_punctuation_and_copy_number(self):
        self.note("Trip plan.md", BODY + " one")
        self.note("Projects/trip-plan.md", BODY + " two")
        self.note("Projects/trip-plan 2.md", BODY + " three")
        self.assertEqual(json_result(self.vault)["possible_duplicates"],
                         [["Projects/trip-plan 2.md", "Projects/trip-plan.md", "Trip plan.md"]])

    def test_numeric_names_keep_their_number(self):
        self.note("Daily/2026-12-21.md", BODY + " one")
        self.note("Daily/2026-12-22.md", BODY + " two")
        self.assertEqual(json_result(self.vault)["possible_duplicates"], [])

    def test_same_body_groups_two(self):
        self.note("A.md", BODY)
        self.note("B/other.md", BODY.lower().replace(" ", "   "))
        self.assertEqual(json_result(self.vault)["possible_duplicates"], [["A.md", "B/other.md"]])

    def test_transitive_group_of_three(self):
        self.note("A.md", BODY + " aa")
        self.note("B.md", BODY + " aa")
        self.note("Sub/B.md", "different text entirely")
        self.assertEqual(json_result(self.vault)["possible_duplicates"],
                         [["A.md", "B.md", "Sub/B.md"]])

    def test_short_body_not_matched(self):
        self.note("A.md", "too short")
        self.note("B.md", "too short")
        self.assertEqual(json_result(self.vault)["possible_duplicates"], [])


if __name__ == "__main__":
    unittest.main()