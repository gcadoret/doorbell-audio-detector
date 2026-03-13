from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np


logger = logging.getLogger(__name__)


def is_signal_loud_enough(samples: np.ndarray, threshold: float) -> bool:
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    return peak >= threshold


def estimate_frequency(samples: np.ndarray, sample_rate: int) -> float | None:
    if samples.size == 0:
        return None

    window = np.blackman(samples.size)
    fft_data = np.abs(np.fft.rfft(samples * window)) ** 2
    if fft_data.size < 3 or not np.any(fft_data[1:]):
        return None

    peak_index = int(fft_data[1:].argmax() + 1)
    if peak_index >= fft_data.size - 1:
        return peak_index * sample_rate / samples.size

    y0, y1, y2 = np.log(np.maximum(fft_data[peak_index - 1 : peak_index + 2], 1e-12))
    denominator = 2 * y1 - y2 - y0
    offset = 0.0 if abs(denominator) < 1e-12 else 0.5 * (y2 - y0) / denominator
    return (peak_index + offset) * sample_rate / samples.size


class FrequencyMatcher:
    def __init__(self, sequence: Sequence[Sequence[float]], tolerance_hz: float) -> None:
        if not sequence:
            raise ValueError("At least one frequency slot is required.")
        self.sequence = tuple(tuple(slot) for slot in sequence)
        self.tolerance_hz = tolerance_hz
        self._position = 0

    def reset(self) -> None:
        self._position = 0

    def process(self, frequency: float) -> bool:
        if self._matches_slot(frequency, self._position):
            self._position += 1
            if self._position == len(self.sequence):
                self.reset()
                return True
            return False

        self._position = 1 if self._matches_slot(frequency, 0) else 0
        return False

    def _matches_slot(self, frequency: float, index: int) -> bool:
        if not 0 <= index < len(self.sequence):
            return False
        return any(abs(frequency - expected) <= self.tolerance_hz for expected in self.sequence[index])


@dataclass(frozen=True)
class DetectorSettings:
    sample_rate: int
    chunk_size: int
    threshold: float
    tolerance_hz: float
    sequence: tuple[tuple[float, ...], ...]
    cooldown_seconds: float
    input_device: str | None = None


class AudioDetector:
    def __init__(self, settings: DetectorSettings) -> None:
        self.settings = settings
        self.matcher = FrequencyMatcher(settings.sequence, settings.tolerance_hz)
        self._last_detection = 0.0

    def process_samples(self, samples: np.ndarray) -> float | None:
        flattened = np.asarray(samples, dtype=np.float64).reshape(-1)
        if not is_signal_loud_enough(flattened, self.settings.threshold):
            return None

        detected_frequency = estimate_frequency(flattened, self.settings.sample_rate)
        if detected_frequency is None:
            return None

        logger.debug("Detected dominant frequency %.2f Hz", detected_frequency)
        if not self.matcher.process(detected_frequency):
            return None

        now = time.monotonic()
        if now - self._last_detection < self.settings.cooldown_seconds:
            logger.debug("Detection ignored because cooldown is active.")
            return None

        self._last_detection = now
        return detected_frequency

    def listen(
        self,
        on_detected: Callable[[float], None],
        *,
        stop_after_detection: bool = False,
        max_chunks: int | None = None,
    ) -> float | None:
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError(
                "The 'sounddevice' dependency is required to listen to the microphone."
            ) from exc

        processed_chunks = 0
        with sd.InputStream(
            samplerate=self.settings.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self.settings.chunk_size,
            device=self.settings.input_device,
        ) as stream:
            while max_chunks is None or processed_chunks < max_chunks:
                frames, overflowed = stream.read(self.settings.chunk_size)
                processed_chunks += 1
                if overflowed:
                    logger.warning("Audio input overflowed; some samples may have been dropped.")

                detected_frequency = self.process_samples(frames)
                if detected_frequency is None:
                    continue

                on_detected(detected_frequency)
                if stop_after_detection:
                    return detected_frequency

        return None
