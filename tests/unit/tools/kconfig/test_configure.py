"""Unit tests for the Kconfig configure script."""

from __future__ import annotations

from tests.unit.support.test_fakes import FakeFileTree
from tools.kconfig.configure import main

_ROOT = """\
menuconfig BTSIG
	bool "Bluetooth SIG characteristic codecs"
	default y

if BTSIG
source "btsig/generated/Kconfig"
endif
"""

_CHILD = """\
rsource "example/Kconfig"
"""

_EXAMPLE = """\
config BTSIG_CHAR_EXAMPLE
	bool "Example"
	default y
"""


def test_configure_writes_default_then_applies_fragment(unit_files: FakeFileTree) -> None:
    root = unit_files.root
    kconfig = unit_files.write("btsig/Kconfig", _ROOT)
    unit_files.write("btsig/generated/Kconfig", _CHILD)
    unit_files.write("btsig/generated/example/Kconfig", _EXAMPLE)
    config = root / "build" / ".config"
    header = root / "build" / "autoconf.h"
    arguments = [str(kconfig), str(root), str(config), str(header)]

    assert main(arguments) == 0
    config_text = config.read_text(encoding="utf-8")
    header_text = header.read_text(encoding="utf-8")
    assert "CONFIG_BTSIG_CHAR_EXAMPLE=y" in config_text
    assert "#define CONFIG_BTSIG_CHAR_EXAMPLE 1" in header_text

    fragment = unit_files.write("disable.conf", "# CONFIG_BTSIG_CHAR_EXAMPLE is not set\n")
    assert main([*arguments, str(fragment)]) == 0
    config_text = config.read_text(encoding="utf-8")
    header_text = header.read_text(encoding="utf-8")
    assert "CONFIG_BTSIG_CHAR_EXAMPLE=y" not in config_text
    assert "CONFIG_BTSIG_CHAR_EXAMPLE" not in header_text


_HOST_ROOT = """\
config BTSIG_HOST_CATALOGUE
	bool
	default y

menuconfig BTSIG
	bool "Bluetooth SIG characteristic codecs"
	default y

if BTSIG
source "btsig/generated/Kconfig"
endif
"""

_MODULE_ROOT = """\
menuconfig BTSIG
	bool "Bluetooth SIG characteristic codecs"
	default y

if BTSIG
source "btsig/generated/Kconfig"
endif
"""

_HOST_EXAMPLE = """\
config BTSIG_CHAR_EXAMPLE
	bool "Example"
	default y if BTSIG_HOST_CATALOGUE
"""


def test_configure_enables_catalogue_only_when_host_symbol_is_set(unit_files: FakeFileTree) -> None:
    root = unit_files.root
    unit_files.write("btsig/generated/Kconfig", _CHILD)
    unit_files.write("btsig/generated/example/Kconfig", _HOST_EXAMPLE)
    config = root / "build" / ".config"
    header = root / "build" / "autoconf.h"

    host_kconfig = unit_files.write("btsig/Kconfig", _HOST_ROOT)
    assert main([str(host_kconfig), str(root), str(config), str(header)]) == 0
    host_config = config.read_text(encoding="utf-8")
    assert "CONFIG_BTSIG_HOST_CATALOGUE=y" in host_config
    assert "CONFIG_BTSIG_CHAR_EXAMPLE=y" in host_config

    module_kconfig = unit_files.write("btsig/Kconfig", _MODULE_ROOT)
    config.unlink()
    assert main([str(module_kconfig), str(root), str(config), str(header)]) == 0
    module_config = config.read_text(encoding="utf-8")
    assert "CONFIG_BTSIG_CHAR_EXAMPLE=y" not in module_config
    assert "CONFIG_BTSIG_HOST_CATALOGUE" not in module_config

    fragment = unit_files.write("enable.conf", "CONFIG_BTSIG_CHAR_EXAMPLE=y\n")
    assert main([str(module_kconfig), str(root), str(config), str(header), str(fragment)]) == 0
    selected = config.read_text(encoding="utf-8")
    assert "CONFIG_BTSIG_CHAR_EXAMPLE=y" in selected
