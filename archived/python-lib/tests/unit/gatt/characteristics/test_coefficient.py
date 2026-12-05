"""Tests for Coefficient characteristic (0x2AE8)."""

from __future__ import annotations

import pytest

from bluetooth_sig.gatt.characteristics import CoefficientCharacteristic
from tests.unit.gatt.characteristics.test_characteristic_common import CharacteristicTestData, CommonCharacteristicTests


class TestCoefficientCharacteristic(CommonCharacteristicTests):
    """Test suite for Coefficient characteristic."""

    @pytest.fixture
    def characteristic(self) -> CoefficientCharacteristic:
        """Return a Coefficient characteristic instance."""
        return CoefficientCharacteristic()

    @pytest.fixture
    def expected_uuid(self) -> str:
        """Return the expected UUID for Coefficient characteristic."""
        return "2AE8"

    @pytest.fixture
    def valid_test_data(self) -> list[CharacteristicTestData]:
        """Return valid test data for coefficient."""
        return [
            CharacteristicTestData(
                input_data=bytearray([0x00, 0x00, 0x00, 0x00]), expected_value=0.0, description="Zero coefficient"
            ),
            CharacteristicTestData(
                input_data=bytearray([0x00, 0x00, 0x80, 0x3F]), expected_value=1.0, description="One coefficient"
            ),
            CharacteristicTestData(
                input_data=bytearray([0x00, 0x00, 0x20, 0x40]),
                expected_value=2.5,
                description="Positive fractional coefficient",
            ),
            CharacteristicTestData(
                input_data=bytearray([0x00, 0x00, 0xC0, 0xBF]), expected_value=-1.5, description="Negative coefficient"
            ),
            CharacteristicTestData(
                input_data=bytearray([0x00, 0x00, 0xC8, 0x42]), expected_value=100.0, description="Large coefficient"
            ),
        ]

    def test_zero_coefficient(self) -> None:
        """Test zero coefficient value."""
        char = CoefficientCharacteristic()
        result = char.parse_value(bytearray([0x00, 0x00, 0x00, 0x00]))
        assert result == 0.0

    def test_maximum_coefficient(self) -> None:
        """Test maximum coefficient value."""
        char = CoefficientCharacteristic()
        result = char.parse_value(bytearray([0xFF, 0xFF, 0x7F, 0x7F]))
        assert result == pytest.approx(3.4028234663852886e38, rel=1e-5)
