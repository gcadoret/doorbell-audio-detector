from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Callable

from .config import NotificationSettings


logger = logging.getLogger(__name__)

HOME_ASSISTANT_SOURCE = "doorbell-audio-detector"


def notify_home_assistant(
    settings: NotificationSettings,
    *,
    client_factory: Callable[[], Any] | None = None,
    detected_at: datetime | None = None,
) -> bool:
    if not settings.enabled:
        logger.info("Notifier disabled; skipping MQTT publication.")
        return False

    if not settings.mqtt_username or not settings.mqtt_password:
        logger.warning("Missing MQTT credentials; notification skipped.")
        return False

    payload = json.dumps(
        {
            "source": HOME_ASSISTANT_SOURCE,
            "detected_at": (detected_at or datetime.now(timezone.utc)).isoformat(),
        }
    )

    client = None
    try:
        client = client_factory() if client_factory is not None else _build_default_client()
        client.username_pw_set(settings.mqtt_username, settings.mqtt_password)
        client.connect(settings.mqtt_host, settings.mqtt_port, keepalive=60)
        client.loop_start()
        message_info = client.publish(settings.mqtt_topic, payload)
        if hasattr(message_info, "wait_for_publish"):
            message_info.wait_for_publish()
        result_code = getattr(message_info, "rc", 0)
        if result_code != 0:
            raise RuntimeError(f"MQTT publish failed with rc={result_code}")
        return True
    except Exception as exc:
        logger.error("Unable to publish MQTT doorbell notification: %s", exc)
        return False
    finally:
        if client is not None:
            try:
                client.loop_stop()
            except Exception:
                logger.debug("Failed to stop MQTT client loop cleanly.", exc_info=True)
            try:
                client.disconnect()
            except Exception:
                logger.debug("Failed to disconnect MQTT client cleanly.", exc_info=True)


def _build_default_client() -> Any:
    try:
        import paho.mqtt.client as mqtt
    except ImportError as exc:
        raise RuntimeError("The 'paho-mqtt' dependency is required for MQTT notifications.") from exc

    if hasattr(mqtt, "CallbackAPIVersion"):
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    return mqtt.Client()


class DoorbellNotifier:
    def __init__(self, settings: NotificationSettings, *, client_factory: Callable[[], Any] | None = None) -> None:
        self.settings = settings
        self.client_factory = client_factory

    def notify(self) -> bool:
        return notify_home_assistant(self.settings, client_factory=self.client_factory)
