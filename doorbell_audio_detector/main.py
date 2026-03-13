from __future__ import annotations

import argparse
import logging

from .config import load_settings
from .detector import AudioDetector
from .notifier import DoorbellNotifier


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doorbell-listen",
        description="Detect a configured doorbell frequency sequence and trigger a notification.",
    )
    parser.add_argument(
        "--env-file",
        default=None,
        help="Optional path to a .env file. Defaults to .env in the current directory if present.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Stop after the first successful detection.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = load_settings(args.env_file)

    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    detector = AudioDetector(settings.detector)
    notifier = DoorbellNotifier(settings.notifier)

    def handle_detection(frequency: float) -> None:
        logging.info("Doorbell detected around %.2f Hz", frequency)
        notifier.notify()

    try:
        detector.listen(handle_detection, stop_after_detection=args.once)
    except KeyboardInterrupt:
        logging.info("Interrupted by user.")
    except Exception:
        logging.exception("Doorbell detector stopped unexpectedly.")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
