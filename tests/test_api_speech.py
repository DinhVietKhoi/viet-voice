import unittest
from unittest.mock import patch

from pydantic import ValidationError

from backend.app import NarrationRequest, create_narration


class SpeechRequestTests(unittest.TestCase):
    def test_old_requests_keep_native_punctuation(self):
        request = NarrationRequest(text="Ngoại gọi tôi về.")
        self.assertIsNone(request.punctuation_pauses)
        self.assertEqual(request.pronunciation_dictionary, {})

    def test_invalid_settings_are_rejected_before_queueing(self):
        invalid_settings = [
            {"punctuation_pauses": {"comma": float("nan")}},
            {"punctuation_pauses": {"comma": True}},
            {"punctuation_pauses": {"unknown": 0.5}},
            {"punctuation_pauses": {"ellipsis": 5.1}},
            {"pronunciation_dictionary": {"Ngân": 123}},
            {"pronunciation_dictionary": {"Ngân": "[pause=1s]"}},
        ]
        for settings in invalid_settings:
            with self.subTest(settings=settings), self.assertRaises(ValidationError):
                NarrationRequest(text="Ngân gọi.", **settings)

    def test_request_passes_options_without_changing_subtitle_text(self):
        original_text = "Ngân gọi, ngoại ơi…"
        request = NarrationRequest(
            text=original_text, punctuation_pauses={"ellipsis": 1.5},
            pronunciation_dictionary={"Ngân": "Ngần"},
        )
        with patch("backend.app.narration_jobs.create_job", return_value={"id": "fixture"}) as create_job:
            self.assertEqual(create_narration(request), {"id": "fixture"})
        self.assertEqual(create_job.call_args.args[0], original_text)
        self.assertEqual(create_job.call_args.kwargs["pronunciation_dictionary"], {"Ngân": "Ngần"})
        self.assertEqual(create_job.call_args.kwargs["punctuation_pauses"]["ellipsis"], 1.5)


if __name__ == "__main__":
    unittest.main()
