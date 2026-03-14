# Doorbell Audio Detector

Small Python project that runs on a Raspberry Pi, listens to microphone input, detects the doorbell frequency sequence, and publishes an MQTT event for Home Assistant.

This version is designed to work with Home Assistant, MQTT, and Frigate.

## End-to-End Flow

```text
Raspberry Pi (microphone)
doorbell-audio-detector
        ↓
        MQTT
        ↓
Mosquitto
        ↓
Home Assistant automation
        ↓
Frigate snapshot
        ↓
mobile notification with image
```

## Features

- Detects a configurable frequency sequence from microphone input.
- Publishes a JSON message to Home Assistant over MQTT.
- Uses username/password authentication with the MQTT broker.
- Fits a Home Assistant workflow based on Mosquitto, Frigate, and the mobile app.
- Keeps running even if the MQTT broker is temporarily unreachable.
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

2. Fill in the MQTT settings in `.env`:

- `MQTT_HOST`
- `MQTT_PORT`
- `MQTT_USERNAME`
- `MQTT_PASSWORD`
- `MQTT_TOPIC`

3. Adjust the detection sequence if needed:

- `DOORBELL_FREQUENCY_SEQUENCE=3766;80|892`
- each `;` separates one step in the chime sequence
- each `|` adds an alternative accepted frequency for the same step

## Published MQTT Payload

The detector publishes to `home/doorbell/ring` by default with this JSON structure:

```json
{
  "source": "doorbell-audio-detector",
  "detected_at": "2026-03-14T12:30:00+00:00"
}
```

## Home Assistant Setup

To use this project as intended, you should set up the following in Home Assistant:

1. Add an MQTT broker.
   Most installations use Mosquitto, either as a Home Assistant add-on or as an external broker.

2. Enable the MQTT integration in Home Assistant.
   Home Assistant must subscribe to the `home/doorbell/ring` topic published by this project.

3. Add Frigate to Home Assistant.
   The automation example below assumes Frigate exposes a camera entity such as `camera.entree`.

4. Make sure the Home Assistant mobile app is configured.
   The example automation uses a mobile notification service such as `notify.mobile_app_s24`.

5. Add a Home Assistant automation that reacts to the MQTT event, creates a snapshot, and sends the mobile notification.

## Example Home Assistant Automation

A ready-to-copy example is available in [examples/home_assistant_doorbell_automation.yaml](examples/home_assistant_doorbell_automation.yaml).

This automation does the following:

- listens to the `home/doorbell/ring` MQTT topic
- asks Home Assistant to create a snapshot from the Frigate camera entity
- waits 2 seconds
- sends a mobile notification with the captured image

Before using it, replace these values with your own:

- `camera.entree`
- `notify.mobile_app_s24`
- `/lovelace/default_view`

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

The tests do not access the real microphone or a real MQTT broker:

```bash
python -m unittest discover -s tests -v
```

## Quick Architecture

- `doorbell_audio_detector/config.py`: loads environment variables.
- `doorbell_audio_detector/detector.py`: FFT, filtering, and sequence matching.
- `doorbell_audio_detector/notifier.py`: MQTT publishing to Home Assistant.
- `doorbell_audio_detector/main.py`: CLI entry point.
