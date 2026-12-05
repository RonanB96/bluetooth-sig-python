"""Unit tests for characteristic Kconfig text."""

from types import SimpleNamespace

from tools.gss_ir.emission.kconfig import _characteristic_kconfig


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
