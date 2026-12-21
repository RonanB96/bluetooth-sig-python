"""Normalised GATT descriptor mappings."""

from .model import GattDescriptorSchema
from .normalise import DESCRIPTOR_PREFIX, normalise_descriptors

__all__ = [
    "DESCRIPTOR_PREFIX",
    "GattDescriptorSchema",
    "normalise_descriptors",
]
