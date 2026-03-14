import json
import unittest
from datetime import datetime, timezone

from doorbell_audio_detector.config import NotificationSettings
from doorbell_audio_detector.notifier import DoorbellNotifier, notify_home_assistant


class FakeMessageInfo:
    def __init__(self, rc: int = 0) -> None:
        self.rc = rc
        self.waited = False

    def wait_for_publish(self) -> None:
        self.waited = True


class RecordingMqttClient:
    def __init__(self, *, should_fail_connect: bool = False, publish_rc: int = 0) -> None:
        self.should_fail_connect = should_fail_connect
        self.publish_rc = publish_rc
        self.username = None
        self.password = None
        self.connected_to = None
        self.loop_started = False
        self.published = []
        self.disconnected = False
        self.message_info = FakeMessageInfo(rc=publish_rc)

    def username_pw_set(self, username, password) -> None:  # noqa: ANN001
        self.username = username
        self.password = password

    def connect(self, host, port, keepalive=60) -> None:  # noqa: ANN001
        if self.should_fail_connect:
            raise OSError("broker unreachable")
        self.connected_to = (host, port, keepalive)

    def loop_start(self) -> None:
        self.loop_started = True

    def publish(self, topic, payload):  # noqa: ANN001
        self.published.append((topic, payload))
        return self.message_info

    def loop_stop(self) -> None:
        self.loop_started = False

    def disconnect(self) -> None:
        self.disconnected = True


class NotifierTests(unittest.TestCase):
    def build_settings(self, **overrides) -> NotificationSettings:
        base = NotificationSettings(
            enabled=True,
            mqtt_host="10.0.0.22",
            mqtt_port=1883,
            mqtt_username="ha-user",
            mqtt_password="ha-pass",
            mqtt_topic="home/doorbell/ring",
        )
        return NotificationSettings(**{**base.__dict__, **overrides})

    def test_notify_home_assistant_publishes_expected_payload(self) -> None:
        client = RecordingMqttClient()
        detected_at = datetime(2026, 3, 14, 12, 30, 0, tzinfo=timezone.utc)

        result = notify_home_assistant(
            self.build_settings(),
            client_factory=lambda: client,
            detected_at=detected_at,
        )

        self.assertTrue(result)
        self.assertEqual(client.connected_to, ("10.0.0.22", 1883, 60))
        self.assertEqual(client.username, "ha-user")
        self.assertEqual(client.password, "ha-pass")
        self.assertTrue(client.disconnected)
        self.assertEqual(len(client.published), 1)
        topic, payload = client.published[0]
        self.assertEqual(topic, "home/doorbell/ring")
        self.assertEqual(
            json.loads(payload),
            {
                "source": "doorbell-audio-detector",
                "detected_at": "2026-03-14T12:30:00+00:00",
            },
        )

    def test_notify_home_assistant_handles_unreachable_broker(self) -> None:
        client = RecordingMqttClient(should_fail_connect=True)

        result = notify_home_assistant(self.build_settings(), client_factory=lambda: client)

        self.assertFalse(result)

    def test_notify_home_assistant_skips_when_credentials_are_missing(self) -> None:
        client = RecordingMqttClient()

        result = notify_home_assistant(
            self.build_settings(mqtt_username=None),
            client_factory=lambda: client,
        )

        self.assertFalse(result)
        self.assertEqual(client.published, [])

    def test_doorbell_notifier_delegates_to_mqtt_notification(self) -> None:
        client = RecordingMqttClient()
        notifier = DoorbellNotifier(self.build_settings(), client_factory=lambda: client)

        result = notifier.notify()

        self.assertTrue(result)
        self.assertEqual(len(client.published), 1)
