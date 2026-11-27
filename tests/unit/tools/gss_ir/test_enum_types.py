"""Unit tests for shared C enumeration naming."""

from __future__ import annotations

import pytest

from tools.gss_ir.enum_types import EnumerationTypeError, assign_enumeration_names


def test_duplicate_enumeration_name_is_rejected() -> None:
    groups = (
        ("left", (("org.bluetooth.characteristic.alpha", "flags", "btsig_flags"),)),
        ("right", (("org.bluetooth.characteristic.alpha", "flags", "btsig_flags"),)),
    )

    with pytest.raises(EnumerationTypeError, match="btsig_alpha_flags names two enumerations"):
        assign_enumeration_names(groups, set())
