import unittest

import numpy as np

from doorbell_audio_detector.detector import (
    AudioDetector,
    DetectorSettings,
    FrequencyMatcher,
    estimate_frequency,
)


def sine_wave(frequency: float, *, sample_rate: int, chunk_size: int, amplitude: int = 10_000) -> np.ndarray:
    timeline = np.arange(chunk_size) / sample_rate
    return np.sin(2 * np.pi * frequency * timeline) * amplitude


class DetectorTests(unittest.TestCase):
    def test_estimate_frequency_finds_sine_peak(self) -> None:
        samples = sine_wave(3766, sample_rate=48_000, chunk_size=8_000)
        estimated = estimate_frequency(samples, 48_000)

        self.assertIsNotNone(estimated)
        self.assertAlmostEqual(estimated, 3766, delta=2.0)

    def test_frequency_matcher_detects_sequence_with_alternative(self) -> None:
        matcher = FrequencyMatcher(((3766.0,), (80.0, 892.0)), tolerance_hz=50.0)

        self.assertFalse(matcher.process(3750.0))
        self.assertTrue(matcher.process(900.0))

    def test_frequency_matcher_resets_on_wrong_order(self) -> None:
        matcher = FrequencyMatcher(((3766.0,), (80.0, 892.0)), tolerance_hz=50.0)

        self.assertFalse(matcher.process(900.0))
        self.assertFalse(matcher.process(3766.0))
        self.assertTrue(matcher.process(892.0))

    def test_audio_detector_only_triggers_after_full_sequence(self) -> None:
        settings = DetectorSettings(
            sample_rate=48_000,
            chunk_size=8_000,
            threshold=600.0,
            tolerance_hz=50.0,
            sequence=((3766.0,), (80.0, 892.0)),
            cooldown_seconds=0.0,
        )
        detector = AudioDetector(settings)

        first_chunk = sine_wave(3766.0, sample_rate=settings.sample_rate, chunk_size=settings.chunk_size)
        second_chunk = sine_wave(892.0, sample_rate=settings.sample_rate, chunk_size=settings.chunk_size)

        self.assertIsNone(detector.process_samples(first_chunk))
        self.assertIsNotNone(detector.process_samples(second_chunk))
