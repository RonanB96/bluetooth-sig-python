"""Unit tests for characteristic Kconfig text."""

from types import SimpleNamespace

from tools.gss_ir.emission.kconfig import _characteristic_kconfig, _descriptor_kconfig, _kconfig_index


def test_kconfig_prompt_line_stays_within_eighty_columns() -> None:
    item = SimpleNamespace(
        name="example",
        description="The temperature value is reported again and again for a long characteristic description.",
        pascal_name="Example",
        identifier="org.bluetooth.characteristic.example",
        uuid=1,
    )

    text = _characteristic_kconfig(item)
    bool_line = next(line for line in text.splitlines() if '\tbool "' in line)
    columns = 7 + len(bool_line)

    assert columns <= 80
    assert "(0x0001)" in bool_line


def test_kconfig_prompt_renders_display_notation() -> None:
    item = SimpleNamespace(
        name="ozone",
        description="Ozone (O\\textsubscript{3}) concentration.",
        pascal_name="Ozone",
        identifier="org.bluetooth.characteristic.ozone_concentration",
        uuid=0x2BD4,
    )

    text = _characteristic_kconfig(item)

    assert "Ozone (O₃) concentration." in text
    assert "\\textsubscript" not in text


def test_kconfig_index_uses_rsource_relative_to_generated() -> None:
    text = _kconfig_index(["temperature", "humidity"])

    assert text == 'rsource "humidity/Kconfig"\nrsource "temperature/Kconfig"\n'


def test_characteristic_kconfig_defaults_on_for_host_catalogue() -> None:
    item = SimpleNamespace(
        name="temperature",
        description="The Temperature characteristic is used to represent a temperature.",
        pascal_name="Temperature",
        identifier="org.bluetooth.characteristic.temperature",
        uuid=0x2A6E,
    )

    text = _characteristic_kconfig(item)

    assert "config BTSIG_CHAR_TEMPERATURE" in text
    assert "\tdefault y if BTSIG_HOST_CATALOGUE\n" in text
    assert "\tdefault y\n" not in text
    assert "(0x2A6E)" in text


def test_descriptor_kconfig_defaults_on_for_host_catalogue() -> None:
    item = SimpleNamespace(
        name="client_characteristic_configuration",
        description="Client Characteristic Configuration.",
        pascal_name="ClientCharacteristicConfiguration",
        identifier="org.bluetooth.descriptor.gatt.client_characteristic_configuration",
        uuid=0x2902,
    )

    text = _descriptor_kconfig(item)

    assert "config BTSIG_DESC_CLIENT_CHARACTERISTIC_CONFIGURATION" in text
    assert "\tdefault y if BTSIG_HOST_CATALOGUE\n" in text
    assert "\tdefault y\n" not in text
    assert "(0x2902)" in text
