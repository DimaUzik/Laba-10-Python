import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "meme_quiz"))

from app import calculate_result, create_app, validate_answers  # noqa: E402
from quiz_data import MEMES, QUESTIONS  # noqa: E402


class QuizLogicTests(unittest.TestCase):
    def test_all_first_options_give_known_meme(self):
        self.assertIn(calculate_result([0] * len(QUESTIONS)), MEMES)

    def test_chad_answers(self):
        answers = [1, 1, 1, 0, 3, 3]
        self.assertEqual(calculate_result(answers), "chad")

    def test_doge_answers(self):
        answers = [2, 2, 0, 3, 1, 2]
        self.assertEqual(calculate_result(answers), "doge")

    def test_validate_ok(self):
        self.assertTrue(validate_answers([0] * len(QUESTIONS)))

    def test_validate_bad(self):
        self.assertFalse(validate_answers([0]))
        self.assertFalse(validate_answers("abc"))
        self.assertFalse(validate_answers([9] * len(QUESTIONS)))
        self.assertFalse(validate_answers([True] * len(QUESTIONS)))

    def test_every_option_points_to_existing_meme(self):
        for question in QUESTIONS:
            for option in question["options"]:
                for meme in option["points"]:
                    self.assertIn(meme, MEMES)


class WebTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.app = create_app(self.path)
        self.client = self.app.test_client()

    def tearDown(self):
        os.remove(self.path)

    def test_index(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Який ти мем?", response.get_data(as_text=True))

    def test_questions_do_not_leak_points(self):
        data = self.client.get("/api/questions").get_json()
        self.assertEqual(len(data), len(QUESTIONS))
        self.assertNotIn("points", data[0]["options"][0])

    def test_result_and_stats(self):
        response = self.client.post("/api/result", json={"answers": [1, 1, 1, 0, 3, 3]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["key"], "chad")
        stats = self.client.get("/stats").get_data(as_text=True)
        self.assertIn("Гігачад", stats)
        self.assertIn("Усього пройдено тестів: 1", stats)

    def test_result_bad_request(self):
        response = self.client.post("/api/result", json={"answers": [1]})
        self.assertEqual(response.status_code, 400)
        response = self.client.post("/api/result", data="not json")
        self.assertEqual(response.status_code, 400)

    def test_meme_page(self):
        self.assertEqual(self.client.get("/meme/doge").status_code, 200)
        self.assertEqual(self.client.get("/meme/unknown").status_code, 404)


if __name__ == "__main__":
    unittest.main()
