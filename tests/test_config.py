import os
import unittest
from unittest.mock import patch

from doorbell_audio_detector.config import DEFAULT_FREQUENCY_SEQUENCE, load_settings, parse_frequency_sequence


class ConfigTests(unittest.TestCase):
    def test_parse_frequency_sequence_uses_default_when_missing(self) -> None:
        self.assertEqual(parse_frequency_sequence(None), DEFAULT_FREQUENCY_SEQUENCE)

    def test_parse_frequency_sequence_supports_alternative_slots(self) -> None:
        self.assertEqual(parse_frequency_sequence("3766;80|892"), ((3766.0,), (80.0, 892.0)))

    def test_load_settings_reads_environment_values(self) -> None:
        env = {
            "DOORBELL_SAMPLE_RATE": "44100",
            "DOORBELL_CHUNK_SIZE": "4096",
            "DOORBELL_THRESHOLD": "250",
            "DOORBELL_TOLERANCE_HZ": "12.5",
            "DOORBELL_FREQUENCY_SEQUENCE": "1000|1010;800",
            "DOORBELL_COOLDOWN_SECONDS": "3",
            "DOORBELL_INPUT_DEVICE": "USB Mic",
            "MQTT_HOST": "10.0.0.22",
            "MQTT_PORT": "1883",
            "MQTT_USERNAME": "ha-user",
            "MQTT_PASSWORD": "ha-pass",
            "MQTT_TOPIC": "home/doorbell/ring",
            "DOORBELL_LOG_LEVEL": "debug",
        }

        with patch.dict(os.environ, env, clear=True):
            settings = load_settings("/tmp/doorbell-env-does-not-exist")

        self.assertEqual(settings.detector.sample_rate, 44100)
        self.assertEqual(settings.detector.chunk_size, 4096)
        self.assertEqual(settings.detector.sequence, ((1000.0, 1010.0), (800.0,)))
        self.assertEqual(settings.detector.input_device, "USB Mic")
        self.assertEqual(settings.notifier.mqtt_host, "10.0.0.22")
        self.assertEqual(settings.notifier.mqtt_port, 1883)
        self.assertEqual(settings.notifier.mqtt_username, "ha-user")
        self.assertEqual(settings.notifier.mqtt_password, "ha-pass")
        self.assertEqual(settings.notifier.mqtt_topic, "home/doorbell/ring")
        self.assertEqual(settings.log_level, "DEBUG")
