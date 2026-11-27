"""Unit tests for the matching normaliser module."""

from __future__ import annotations

import yaml

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.utf8 import parse_utf8_size, parse_utf8_type


def test_utf8s_and_utf8s_n_share_one_parser() -> None:
    last_name = yaml.safe_load(
        """
        - field: Last Name
          type: utf8s
          size: variable
          description: UTF-8 string
        """
    )[0]
    fixed_string_8 = yaml.safe_load(
        r"""
        - field: Fixed String
          type: utf8s\{8\}
          size: "8"
          description: UTF-8 string
        """
    )[0]
    fixed_string_16 = yaml.safe_load(
        r"""
        - field: Fixed String
          type: utf8s\{16\}
          size: "16"
          description: UTF-8 string
        """
    )[0]
    variable = parse_utf8_type(last_name["type"])
    eight = parse_utf8_type(fixed_string_8["type"])
    sixteen = parse_utf8_type(fixed_string_16["type"])

    assert variable is not None and variable.capacity is None
    assert parse_utf8_size(str(last_name["size"]), None) is None
    assert eight is not None and eight.capacity == 8
    assert parse_utf8_size(str(fixed_string_8["size"]), 8) == 8
    assert sixteen is not None and sixteen.capacity == 16
    assert parse_utf8_size(str(fixed_string_16["size"]), 16) == 16


def test_utf8_size_range_is_the_octet_maximum() -> None:
    object_name = yaml.safe_load(
        """
        - field: Object Name
          type: utf8s
          size: 0\u2013120
          description: UTF-8 string
        """
    )[0]
    result = parse_utf8_size(str(object_name["size"]), None)

    assert result == 120


def test_utf8_size_variable_with_a_following_range_is_the_octet_maximum() -> None:
    result = parse_utf8_size("variable\n0\u201318", None)

    assert result == 18


def test_utf8_size_above_the_attribute_limit_stays_unsupported() -> None:
    result = parse_utf8_size("0\u2013513", None)

    assert isinstance(result, Unsupported)
    assert result.rule == "utf8"
