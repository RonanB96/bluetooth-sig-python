"""Phrase rules and IR assembly."""

from .ad import iter_ad_type_paths, normalise_ad_path
from .assemble import (
    iter_characteristic_paths,
    normalise_identifier,
    normalise_path,
    repository_root,
)
from .result import Unsupported

__all__ = [
    "Unsupported",
    "iter_ad_type_paths",
    "iter_characteristic_paths",
    "normalise_ad_path",
    "normalise_identifier",
    "normalise_path",
    "repository_root",
]
