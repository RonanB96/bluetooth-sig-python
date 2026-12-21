"""Normalised Service Data remainder schemas."""

from __future__ import annotations

import msgspec

from tools.gss_ir.v1 import IrDocument


class ServiceDataRemainderSchema(msgspec.Struct, frozen=True, kw_only=True):
    """One mapped Service Data UUID and its remainder IR document."""

    identifier: str
    name: str
    uuid: int
    document: IrDocument
