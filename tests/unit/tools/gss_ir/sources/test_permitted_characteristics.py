"""Unit tests for permitted-characteristics YAML reading."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.errors import GssSourceError
from tools.gss_ir.sources.permitted_characteristics import read_permitted_characteristics


def test_permitted_characteristics_reads_service_and_identifier_list(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "ess_permitted_characteristics.yaml",
        "permitted_characteristics:\n"
        " - service: org.bluetooth.service.environmental_sensing\n"
        "   characteristics:\n"
        "    - org.bluetooth.characteristic.temperature\n"
        "    - org.bluetooth.characteristic.humidity\n",
    )

    rows = read_permitted_characteristics(path)

    assert len(rows) == 1
    assert rows[0].service == "org.bluetooth.service.environmental_sensing"
    assert rows[0].characteristics == (
        "org.bluetooth.characteristic.temperature",
        "org.bluetooth.characteristic.humidity",
    )


@pytest.mark.parametrize(
    ("document", "detail"),
    [
        ("{}", "no permitted_characteristics list"),
        ("permitted_characteristics:\n - service: org.bluetooth.service.example\n", "no characteristics list"),
        (
            "permitted_characteristics:\n"
            " - service: org.bluetooth.service.example\n"
            "   characteristics:\n"
            "    - org.bluetooth.characteristic.temperature\n"
            "   requirement: mandatory\n",
            "unsupported keys",
        ),
    ],
)
def test_permitted_characteristics_rejects_incomplete_or_extra_fields(
    unit_files: FakeFileTree,
    document: str,
    detail: str,
) -> None:
    path = unit_files.write("broken_permitted_characteristics.yaml", document)

    with pytest.raises(GssSourceError, match=detail):
        read_permitted_characteristics(path)
