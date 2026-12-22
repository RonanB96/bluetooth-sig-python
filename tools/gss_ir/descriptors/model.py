"""Normalised GATT descriptor schemas."""

from __future__ import annotations

import msgspec

from tools.gss_ir.v1 import IrDocument


class GattDescriptorSchema(msgspec.Struct, frozen=True, kw_only=True):
    """One mapped descriptor UUID and its IR document."""

    identifier: str
    name: str
    uuid: int
    document: IrDocument
