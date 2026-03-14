# Doorbell Audio Detector

Small Python project that detects a frequency sequence from microphone input, then sends a Pushover notification with an RTSP snapshot attached.

It works with [Pushover](https://pushover.net/), so notifications can be received directly on Android and iOS devices.

## Home Assistant Version

A dedicated Home Assistant version is also available here:

[https://github.com/gcadoret/doorbell-audio-detector/tree/home-assistant-mqtt-frigate](https://github.com/gcadoret/doorbell-audio-detector/tree/home-assistant-mqtt-frigate)

## Features

- Detects a configurable frequency sequence from microphone input.
- Sends notifications through [Pushover](https://pushover.net/).
- Supports Android and iOS through the Pushover mobile app.
- Can capture an RTSP camera snapshot and attach it to the notification.
- Loads sensitive values from a `.env` file instead of hardcoding them.
- Includes unit tests and a CLI entry point.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
```

## Configuration

1. Copy the environment template:

```bash
cp .env.example .env
```

2. Fill in the sensitive values in `.env`:

- `PUSHOVER_API_TOKEN`
- `PUSHOVER_USER_KEY`
- `DOORBELL_RTSP_URL`

3. Adjust the detection sequence if needed:

- `DOORBELL_FREQUENCY_SEQUENCE=3766;80|892`
- each `;` separates one step in the chime sequence
- each `|` adds an alternative accepted frequency for the same step

## Usage

Start continuous listening:

```bash
doorbell-listen
```

Stop after the first successful detection:

```bash
doorbell-listen --once
```

Use an explicit environment file:

```bash
doorbell-listen --env-file /path/to/.env
```

## Tests

The tests do not access the network or microphone:

```bash
python -m unittest discover -s tests -v
```

## Quick Architecture

- `doorbell_audio_detector/config.py`: loads environment variables.
- `doorbell_audio_detector/detector.py`: FFT, filtering, and sequence matching.
- `doorbell_audio_detector/notifier.py`: snapshot capture and Pushover delivery.
- `doorbell_audio_detector/main.py`: CLI entry point.
