from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import requests

from .config import NotificationSettings


logger = logging.getLogger(__name__)

PUSHOVER_ENDPOINT = "https://api.pushover.net/1/messages.json"


class SnapshotCapture:
    def __init__(self, rtsp_url: str, output_dir: Path) -> None:
        self.rtsp_url = rtsp_url
        self.output_dir = output_dir

    def capture(self) -> Path:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError(
                "The 'opencv-python-headless' dependency is required for snapshot capture."
            ) from exc

        self.output_dir.mkdir(parents=True, exist_ok=True)
        capture = cv2.VideoCapture(self.rtsp_url)
        if not capture.isOpened():
            capture.release()
            raise RuntimeError("Unable to open the RTSP stream for snapshot capture.")

        success, frame = capture.read()
        capture.release()
        if not success:
            raise RuntimeError("Unable to read a frame from the RTSP stream.")

        filename = self.output_dir / f"doorbell-{datetime.now():%Y%m%d-%H%M%S}.jpg"
        if not cv2.imwrite(str(filename), frame):
            raise RuntimeError(f"Unable to write snapshot to {filename}.")
        return filename


class PushoverNotifier:
    def __init__(self, settings: NotificationSettings, session: requests.Session | None = None) -> None:
        self.settings = settings
        self.session = session or requests.Session()

    def send(self, *, message: str, title: str, attachment: Path | None = None) -> None:
        if not self.settings.enabled:
            logger.info("Notifier disabled; skipping Pushover notification.")
            return

        if not self.settings.pushover_api_token or not self.settings.pushover_user_key:
            logger.warning("Missing Pushover credentials; notification skipped.")
            return

        data = {
            "token": self.settings.pushover_api_token,
            "user": self.settings.pushover_user_key,
            "title": title,
            "message": message,
        }

        if attachment is None:
            response = self.session.post(
                PUSHOVER_ENDPOINT,
                data=data,
                timeout=self.settings.request_timeout_seconds,
            )
            response.raise_for_status()
            return

        with attachment.open("rb") as image_file:
            response = self.session.post(
                PUSHOVER_ENDPOINT,
                data=data,
                files={"attachment": (attachment.name, image_file, "image/jpeg")},
                timeout=self.settings.request_timeout_seconds,
            )
            response.raise_for_status()


class DoorbellNotifier:
    def __init__(
        self,
        settings: NotificationSettings,
        *,
        session: requests.Session | None = None,
        snapshot_capture: SnapshotCapture | None = None,
    ) -> None:
        self.settings = settings
        self.client = PushoverNotifier(settings, session=session)
        self.snapshot_capture = snapshot_capture
        if self.snapshot_capture is None and settings.rtsp_url:
            self.snapshot_capture = SnapshotCapture(settings.rtsp_url, settings.snapshot_dir)

    def notify(self) -> Path | None:
        attachment = None
        if self.snapshot_capture is not None:
            try:
                attachment = self.snapshot_capture.capture()
            except Exception:
                logger.exception("Snapshot capture failed; sending notification without attachment.")

        try:
            self.client.send(
                title=self.settings.notification_title,
                message=self.settings.notification_message,
                attachment=attachment,
            )
        finally:
            if attachment is not None and not self.settings.keep_snapshot and attachment.exists():
                attachment.unlink()

        return attachment if self.settings.keep_snapshot else None
