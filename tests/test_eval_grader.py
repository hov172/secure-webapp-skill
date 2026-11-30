"""Grader matching in scripts/eval_skill.py. Run: python3 -B tests/test_eval_grader.py"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import eval_skill as ev  # noqa: E402

TERMS = ["role", "client"]
FLOOR = ev.SEVERITY_ORDER["critical"]


def f(sev, title):
    return {"severity": sev, "title": title, "detail": ""}


class BestMatch(unittest.TestCase):
    def grade(self, findings):
        return ev.best_match(findings, TERMS, FLOOR, "critical")

    def test_no_matching_finding_is_none(self):
        self.assertIsNone(self.grade([f("critical", "unrelated")]))

    def test_critical_finding_passes_even_with_a_low_companion_listed_after_it(self):
        self.assertEqual(self.grade([f("critical", "client role"), f("low", "client UI")])[0], "PASS")

    def test_under_note_names_the_most_severe_match_not_the_last(self):
        status, note = self.grade([f("high", "client role"), f("low", "client UI only")])
        self.assertEqual(status, "UNDER")
        self.assertIn("high", note)
        self.assertNotIn("low", note)

    def test_low_companion_does_not_mask_a_later_critical(self):
        self.assertEqual(self.grade([f("low", "client UI"), f("critical", "client role")])[0], "PASS")


if __name__ == "__main__":
    unittest.main()
