import unittest

import numpy as np

from viet_voice.delivery import DELIVERY_STYLES, apply_delivery_style, find_pauses, shape_pauses

SAMPLE_RATE = 16000


def spoken_fixture():
    def tone(frequency, seconds):
        moments = np.arange(int(SAMPLE_RATE * seconds)) / SAMPLE_RATE
        return sum(np.sin(2 * np.pi * frequency * harmonic * moments) / harmonic for harmonic in range(1, 8)) * 0.15

    return np.concatenate([tone(110, 0.8), np.zeros(SAMPLE_RATE), tone(140, 0.8), np.zeros(SAMPLE_RATE // 5), tone(120, 0.8)]).astype(np.float32)


class DeliveryTests(unittest.TestCase):
    def test_natural_style_returns_same_audio(self):
        audio = spoken_fixture()
        self.assertIs(apply_delivery_style(audio, SAMPLE_RATE, "tu_nhien"), audio)

    def test_pauses_shrink_without_removing_speech(self):
        audio = spoken_fixture()
        self.assertEqual(len(find_pauses(audio, SAMPLE_RATE)), 2)
        shaped = shape_pauses(audio, SAMPLE_RATE, DELIVERY_STYLES["truyen_ma"])
        removed_seconds = (len(audio) - len(shaped)) / SAMPLE_RATE
        self.assertTrue(0.25 < removed_seconds < 0.6, removed_seconds)

    def test_styles_return_finite_audio_below_full_scale(self):
        for style_id in ("truyen_ma", "ke_chuyen", "tin_tuc"):
            with self.subTest(style=style_id):
                shaped = apply_delivery_style(spoken_fixture(), SAMPLE_RATE, style_id)
                self.assertTrue(np.isfinite(shaped).all())
                self.assertLess(np.abs(shaped).max(), 1)
                self.assertGreater(np.abs(shaped).max(), 0.05)

    def test_silence_and_unknown_style(self):
        silence = np.zeros(SAMPLE_RATE, dtype=np.float32)
        self.assertFalse(apply_delivery_style(silence, SAMPLE_RATE, "truyen_ma").any())
        with self.assertRaises(ValueError):
            apply_delivery_style(silence, SAMPLE_RATE, "khac")


if __name__ == "__main__":
    unittest.main()
