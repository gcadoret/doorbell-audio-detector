import tempfile
import unittest
from pathlib import Path

from doorbell_audio_detector.config import NotificationSettings
from doorbell_audio_detector.notifier import DoorbellNotifier, PushoverNotifier


class DummyResponse:
    def raise_for_status(self) -> None:
        return None


class RecordingSession:
    def __init__(self) -> None:
        self.calls = []

    def post(self, url, data=None, files=None, timeout=None):  # noqa: ANN001
        self.calls.append(
            {
                "url": url,
                "data": data,
                "files": files,
                "timeout": timeout,
            }
        )
        return DummyResponse()


class StaticSnapshotCapture:
    def __init__(self, image_path: Path) -> None:
        self.image_path = image_path

    def capture(self) -> Path:
        return self.image_path


class NotifierTests(unittest.TestCase):
    def build_settings(self, **overrides) -> NotificationSettings:
        base = NotificationSettings(
            enabled=True,
            pushover_api_token="token",
            pushover_user_key="user",
            notification_title="Appel portier",
            notification_message="Quelqu'un sonne",
            request_timeout_seconds=5.0,
            rtsp_url=None,
            snapshot_dir=Path("data/snapshots"),
            keep_snapshot=False,
        )
        return NotificationSettings(**{**base.__dict__, **overrides})

    def test_pushover_notifier_skips_when_credentials_are_missing(self) -> None:
        session = RecordingSession()
        settings = self.build_settings(pushover_api_token=None)

        PushoverNotifier(settings, session=session).send(message="hello", title="title")

        self.assertEqual(session.calls, [])

    def test_doorbell_notifier_sends_attachment_and_cleans_snapshot(self) -> None:
        session = RecordingSession()
        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory) / "frame.jpg"
            image_path.write_bytes(b"fake-jpeg")
            notifier = DoorbellNotifier(
                self.build_settings(),
                session=session,
                snapshot_capture=StaticSnapshotCapture(image_path),
            )

            result = notifier.notify()

        self.assertIsNone(result)
        self.assertEqual(len(session.calls), 1)
        self.assertEqual(session.calls[0]["data"]["token"], "token")
        self.assertIn("attachment", session.calls[0]["files"])
        self.assertFalse(image_path.exists())
