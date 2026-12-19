import sys

from viet_voice import speech as canonical_speech

sys.modules[__name__] = canonical_speech
