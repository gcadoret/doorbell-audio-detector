from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .config import AppSettings, NotificationSettings, load_settings, parse_frequency_sequence
from .detector import AudioDetector, DetectorSettings, FrequencyMatcher, estimate_frequency
from .notifier import DoorbellNotifier, notify_home_assistant


try:
    __version__ = version("doorbell-audio-detector")
except PackageNotFoundError:
    __version__ = "0.1.0"


__all__ = [
    "AppSettings",
    "AudioDetector",
    "DetectorSettings",
    "DoorbellNotifier",
    "FrequencyMatcher",
    "NotificationSettings",
    "__version__",
    "estimate_frequency",
    "load_settings",
    "notify_home_assistant",
    "parse_frequency_sequence",
]
