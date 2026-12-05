"""Tests for AudioOutputDescriptionCharacteristic (2B83)."""

from __future__ import annotations

import pytest

from bluetooth_sig.gatt.characteristics.audio_output_description import AudioOutputDescriptionCharacteristic
from tests.unit.gatt.characteristics.test_characteristic_common import CharacteristicTestData, CommonCharacteristicTests


class TestAudioOutputDescription(CommonCharacteristicTests):
    """Test suite for AudioOutputDescriptionCharacteristic."""

    @pytest.fixture
    def characteristic(self) -> AudioOutputDescriptionCharacteristic:
        return AudioOutputDescriptionCharacteristic()

    @pytest.fixture
    def expected_uuid(self) -> str:
        return "2B83"

    @pytest.fixture
    def valid_test_data(self) -> list[CharacteristicTestData]:
        return [
            CharacteristicTestData(bytearray(b"Speaker"), "Speaker", "Speaker"),
            CharacteristicTestData(bytearray(b""), "", "Empty string"),
        ]
