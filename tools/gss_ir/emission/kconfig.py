"""Render characteristic Kconfig entries and the generated source index."""

from __future__ import annotations

import re

from .model import EmitError, _Characteristic
from .text import _translate_notation

_KCONFIG_NAME = re.compile(r"^[a-z0-9_]+$")
_SENTENCE_END = re.compile(r"[.!?]")
# A bool prompt line is a tab (8 columns), `bool "`, the sentence, ` (0xUUUU)`, and
# the closing quote. 56 leaves that line at 80 columns (kernel coding style).
_PROMPT_LIMIT = 56


def _kconfig_symbol(name: str) -> str:
    """Return ``BTSIG_CHAR_<NAME>`` for a characteristic directory name.

    Args:
        name: Generated directory name.

    Returns:
        Kconfig symbol without the ``CONFIG_`` prefix.

    Raises:
        EmitError: ``name`` is not a lowercase Kconfig suffix.
    """
    if _KCONFIG_NAME.fullmatch(name) is None:
        raise EmitError(f"characteristic name {name!r} is not a Kconfig symbol suffix")
    return f"BTSIG_CHAR_{name.upper()}"


def _descriptor_kconfig_symbol(name: str) -> str:
    """Return ``BTSIG_DESC_<NAME>`` for a descriptor directory name.

    Args:
        name: Generated directory name.

    Returns:
        Kconfig symbol without the ``CONFIG_`` prefix.

    Raises:
        EmitError: ``name`` is not a lowercase Kconfig suffix.
    """
    if _KCONFIG_NAME.fullmatch(name) is None:
        raise EmitError(f"descriptor name {name!r} is not a Kconfig symbol suffix")
    return f"BTSIG_DESC_{name.upper()}"


def _short_sentence(description: str, pascal_name: str) -> str:
    """Return the prompt sentence, at most 56 characters, cut on a word boundary.

    Args:
        description: Characteristic description. An empty value uses ``pascal_name``.
        pascal_name: PascalCase name used when ``description`` is empty.

    Returns:
        One line with whitespace collapsed and quotes removed.
    """
    text = _translate_notation(description).strip()
    if not text:
        text = pascal_name.replace("_", " ")
    else:
        end = _SENTENCE_END.search(text)
        if end is not None:
            text = text[: end.end()]
    sentence = " ".join(text.split()).replace('"', "").replace("'", "")
    if len(sentence) <= _PROMPT_LIMIT:
        return sentence
    boundary = sentence.rfind(" ", 0, _PROMPT_LIMIT + 1)
    if boundary <= 0:
        return sentence[:_PROMPT_LIMIT].rstrip()
    return sentence[:boundary].rstrip()


def _kconfig_entry(symbol: str, item: _Characteristic) -> str:
    """Return one generated codec Kconfig entry.

    Args:
        symbol: Kconfig symbol without the ``CONFIG_`` prefix.
        item: Layout being emitted.

    Returns:
        Kconfig text whose prompt contains the short description and ``0xUUID``.
        The default is on only when ``BTSIG_HOST_CATALOGUE`` is set, so the
        host library keeps the full catalogue and a Zephyr application selects
        each codec.
    """
    sentence = _short_sentence(item.description, item.pascal_name)
    uuid = f"0x{item.uuid:04X}"
    return (
        f"config {symbol}\n"
        f'\tbool "{sentence} ({uuid})"\n'
        f"\tdefault y if BTSIG_HOST_CATALOGUE\n"
        f"\thelp\n"
        f"\t  {item.identifier}\n"
        f"\t  UUID {uuid}. {sentence}\n"
    )


def _characteristic_kconfig(item: _Characteristic) -> str:
    """Return one characteristic Kconfig entry.

    Args:
        item: Layout being emitted.

    Returns:
        Kconfig text whose prompt contains the short description and ``0xUUID``.
    """
    return _kconfig_entry(_kconfig_symbol(item.name), item)


def _descriptor_kconfig(item: _Characteristic) -> str:
    """Return one descriptor Kconfig entry.

    Args:
        item: Layout being emitted.

    Returns:
        Kconfig text whose prompt contains the short description and ``0xUUID``.
    """
    return _kconfig_entry(_descriptor_kconfig_symbol(item.name), item)


def _kconfig_index(names: list[str]) -> str:
    """Return sorted ``rsource`` lines for every characteristic Kconfig.

    ``rsource`` is relative to ``btsig/generated/``, so host Kconfig
    (``srctree`` is the library root) and Zephyr Kconfig (``srctree`` is
    ``ZEPHYR_BASE``) both resolve the generated files.

    Args:
        names: Characteristic directory names.

    Returns:
        Body of ``btsig/generated/Kconfig``.
    """
    lines = [f'rsource "{name}/Kconfig"' for name in sorted(names)]
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


def _descriptor_kconfig_index(names: list[str]) -> str:
    """Return sorted ``rsource`` lines for every descriptor Kconfig.

    Args:
        names: Descriptor directory names.

    Returns:
        Body of ``btsig/generated/descriptors/Kconfig``.
    """
    lines = [f'rsource "{name}/Kconfig"' for name in sorted(names)]
    if not lines:
        return ""
    return "\n".join(lines) + "\n"
