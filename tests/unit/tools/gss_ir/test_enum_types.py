"""Unit tests for shared C enumeration naming."""

from __future__ import annotations

import pytest

from tools.gss_ir.enum_types import PUBLIC_C_TYPE_NAMES, EnumerationTypeError, assign_enumeration_names


def test_duplicate_enumeration_name_is_rejected() -> None:
    groups = (
        ("left", (("org.bluetooth.characteristic.alpha", "flags", "btsig_flags"),)),
        ("right", (("org.bluetooth.characteristic.alpha", "flags", "btsig_flags"),)),
    )

    with pytest.raises(EnumerationTypeError, match="btsig_alpha_flags names two enumerations"):
        assign_enumeration_names(groups, set())


def test_public_type_name_uses_characteristic_qualified_name() -> None:
    groups = (("status", (("org.bluetooth.characteristic.imd_status", "status", "btsig_status"),)),)

    assigned = assign_enumeration_names(groups, set(PUBLIC_C_TYPE_NAMES))

    assert assigned == {
        ("org.bluetooth.characteristic.imd_status", "status"): "btsig_imd_status_status",
    }
