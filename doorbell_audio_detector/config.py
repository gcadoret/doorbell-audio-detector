from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from .detector import DetectorSettings


DEFAULT_FREQUENCY_SEQUENCE = ((3766.0,), (80.0, 892.0))


@dataclass(frozen=True)
class NotificationSettings:
    enabled: bool
    pushover_api_token: str | None
    pushover_user_key: str | None
    notification_title: str
    notification_message: str
    request_timeout_seconds: float
    rtsp_url: str | None
    snapshot_dir: Path
    keep_snapshot: bool


@dataclass(frozen=True)
class AppSettings:
    detector: DetectorSettings
    notifier: NotificationSettings
    log_level: str = "INFO"


def load_settings(env_file: str | os.PathLike[str] | None = None) -> AppSettings:
    load_dotenv(dotenv_path=env_file)

    detector = DetectorSettings(
        sample_rate=_env_int("DOORBELL_SAMPLE_RATE", 48_000),
        chunk_size=_env_int("DOORBELL_CHUNK_SIZE", 8_000),
        threshold=_env_float("DOORBELL_THRESHOLD", 600.0),
        tolerance_hz=_env_float("DOORBELL_TOLERANCE_HZ", 50.0),
        sequence=parse_frequency_sequence(os.getenv("DOORBELL_FREQUENCY_SEQUENCE")),
        cooldown_seconds=_env_float("DOORBELL_COOLDOWN_SECONDS", 10.0),
        input_device=os.getenv("DOORBELL_INPUT_DEVICE") or None,
    )
    notifier = NotificationSettings(
        enabled=_env_bool("DOORBELL_NOTIFIER_ENABLED", True),
        pushover_api_token=os.getenv("PUSHOVER_API_TOKEN") or None,
        pushover_user_key=os.getenv("PUSHOVER_USER_KEY") or None,
        notification_title=os.getenv("DOORBELL_NOTIFICATION_TITLE", "Appel portier"),
        notification_message=os.getenv(
            "DOORBELL_NOTIFICATION_MESSAGE",
            "Un visiteur vient de sonner au portier !",
        ),
        request_timeout_seconds=_env_float("DOORBELL_REQUEST_TIMEOUT_SECONDS", 10.0),
        rtsp_url=os.getenv("DOORBELL_RTSP_URL") or None,
        snapshot_dir=Path(os.getenv("DOORBELL_SNAPSHOT_DIR", "data/snapshots")),
        keep_snapshot=_env_bool("DOORBELL_KEEP_SNAPSHOT", False),
    )
    return AppSettings(
        detector=detector,
        notifier=notifier,
        log_level=os.getenv("DOORBELL_LOG_LEVEL", "INFO").upper(),
    )


def parse_frequency_sequence(raw_value: str | None) -> tuple[tuple[float, ...], ...]:
    if not raw_value:
        return DEFAULT_FREQUENCY_SEQUENCE

    sequence = []
    for slot in raw_value.split(";"):
        values = tuple(float(item.strip()) for item in slot.split("|") if item.strip())
        if values:
            sequence.append(values)

    if not sequence:
        raise ValueError(
            "DOORBELL_FREQUENCY_SEQUENCE must contain one or more slots like '3766;80|892'."
        )
    return tuple(sequence)


def _env_bool(name: str, default: bool) -> bool:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    return default if raw_value is None else int(raw_value)


def _env_float(name: str, default: float) -> float:
    raw_value = os.getenv(name)
    return default if raw_value is None else float(raw_value)
