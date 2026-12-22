import unittest

from records import record_note


def pace(goals, assists, position="C"):
    return {"position": position, "p_goals": goals, "p_assists": assists, "p_points": goals + assists}


class TestRecordNote(unittest.TestCase):
    def test_no_note_below_the_records(self):
        self.assertEqual(record_note(pace(56, 121)), "")

    def test_equalling_a_record_is_not_setting_it(self):
        self.assertEqual(record_note(pace(92, 100)), "")
        self.assertEqual(record_note(pace(50, 163)), "")
        self.assertEqual(record_note(pace(65, 150)), "")

    def test_beating_a_record(self):
        self.assertEqual(
            record_note(pace(93, 60)),
            "On pace for 93 goals (NHL record: 92, Wayne Gretzky, 1981–82)",
        )

    def test_more_than_one_record(self):
        note = record_note(pace(60, 170))
        self.assertIn("170 assists", note)
        self.assertIn("; On pace for 230 points", note)

    def test_defenceman_beating_a_defence_record(self):
        self.assertEqual(
            record_note(pace(30, 103, "D")),
            "On pace for 103 assists (NHL record for a defenceman: 102, Bobby Orr, 1970–71)",
        )

    def test_equalling_a_defence_record_is_not_setting_it(self):
        self.assertEqual(record_note(pace(48, 91, "D")), "")
        self.assertEqual(record_note(pace(37, 102, "D")), "")

    def test_defence_records_ignore_forwards(self):
        self.assertEqual(record_note(pace(60, 110, "C")), "")

    def test_defenceman_beating_the_overall_record_gets_only_that_note(self):
        note = record_note(pace(93, 10, "D"))
        self.assertEqual(note, "On pace for 93 goals (NHL record: 92, Wayne Gretzky, 1981–82)")


if __name__ == "__main__":
    unittest.main()
