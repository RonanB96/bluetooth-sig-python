"""Normalise authored GATT descriptor layouts into IR documents."""

from tools.gss_ir.v1 import DESCRIPTOR_PREFIX

from .model import GattDescriptorSchema
from .normalise import normalise_descriptors

__all__ = [
    "DESCRIPTOR_PREFIX",
    "GattDescriptorSchema",
    "normalise_descriptors",
]
