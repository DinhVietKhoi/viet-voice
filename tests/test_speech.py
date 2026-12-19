import unittest
import io
import types
from unittest.mock import Mock, patch

import numpy as np
import soundfile as sf

from viet_voice import speech


class SpeechTests(unittest.TestCase):
    def test_dictionary_longest_unicode_whole_word_without_cascade(self):
        _, dictionary = speech.validate_speech_options(None, {"Cù Lao": "đảo", "Cù": "cùu", "đảo": "đảo khác", "má": "mạ"})
        self.assertEqual(speech.apply_pronunciation_dictionary("CÙ LAO, má và máy", dictionary), "đảo, mạ và máy")

    def test_invalid_options(self):
        for pauses in ({"typo": 1}, {"comma": float("nan")}, {"comma": True}, {"comma": 5.1}):
            with self.assertRaises(ValueError):
                speech.validate_speech_options(pauses)
        for dictionary in ({"a": "[pause=3s]"}, {"a": "b", "A": "c"}, {"": "b"}):
            with self.assertRaises(ValueError):
                speech.validate_speech_options(None, dictionary)

    def test_dictionary_preserves_valid_and_invalid_pause_markers(self):
        dictionary = {"pause": "nghỉ", "s": "giây", "A": "Anh"}
        self.assertEqual(speech.apply_pronunciation_dictionary("A[pause=1s]B pause", dictionary), "Anh[pause=1s]B nghỉ")
        unchanged_invalid_marker = speech.apply_pronunciation_dictionary("A[pause=bad]B", dictionary)
        self.assertEqual(unchanged_invalid_marker, "Anh[pause=bad]B")
        pauses, _ = speech.validate_speech_options({})
        with self.assertRaises(ValueError):
            speech.build_narration_chunks(unchanged_invalid_marker, .8, pauses, lambda text, max_len: [text])

    def test_pause_boundaries_decimals_quotes_and_marker_override(self):
        pauses, _ = speech.validate_speech_options({})
        chunks = speech.build_narration_chunks('Giá 1.5, bản v1.2…\"\n\nSau đó.[pause=0s]Tiếp.', .8, pauses,
                                               lambda text, max_len: [text] if text else [])
        self.assertEqual(chunks, [('Giá 1.5,', 0), ('bản v1.2…"', .2), ('Sau đó.', 1.2), ('Tiếp.', 0)])

    def test_no_trailing_silence_and_no_marker_only_speech(self):
        pauses, _ = speech.validate_speech_options({})
        self.assertEqual(speech.build_narration_chunks("[pause=5s]", .8, pauses, lambda text, max_len: [text]), [])
        self.assertEqual(speech.build_narration_chunks("Xin chào…", .8, pauses, lambda text, max_len: [text]), [("Xin chào…", 0)])

    def test_requested_threads_reload_shared_model_when_changed(self):
        fake_model = types.SimpleNamespace(sample_rate=8000, synthesize=lambda *arguments, **options: (np.ones(800) * .1, .1))
        create_model = Mock(return_value=fake_model)
        with patch.object(speech, "korva_model", None), patch.object(speech, "korva_model_threads", None), \
                patch.dict("sys.modules", {"korvatts": types.SimpleNamespace(TTS=create_model),
                                          "korvatts.text_processor": types.SimpleNamespace(chunk_text=lambda text, max_len: [text])}):
            first = speech.synthesize_korva("Xin chào.", "huu_dat", 42, num_threads=2)
            speech.synthesize_korva("Xin chào.", "huu_dat", 42, num_threads=2)
            speech.synthesize_korva("Xin chào.", "huu_dat", 42, num_threads=3)
        self.assertEqual(create_model.call_count, 2)
        self.assertEqual(create_model.call_args_list[0].kwargs["num_threads"], 2)
        self.assertEqual(create_model.call_args_list[1].kwargs["num_threads"], 3)
        self.assertAlmostEqual(sf.info(io.BytesIO(first)).duration, .1)


if __name__ == "__main__":
    unittest.main()
