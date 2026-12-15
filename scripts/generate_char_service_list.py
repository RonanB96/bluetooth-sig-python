#!/usr/bin/env python3
"""Generate the current C11 schema coverage reference."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
CLASSIFICATION_PATH = REPOSITORY_ROOT / "generated" / "classification.json"
MANIFEST_PATH = REPOSITORY_ROOT / "generated" / "MANIFEST.json"
OUTPUT_PATH = REPOSITORY_ROOT / "docs" / "source" / "reference" / "characteristics.md"


def _read_json(path: Path) -> dict[str, object]:
    """Read one generated JSON document."""
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"{path} does not contain a JSON object")
    return value


def _string_list(document: dict[str, object], key: str) -> list[str]:
    """Return a list of strings from a generated document."""
    value = document.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{key} is not a list of strings")
    return value


def _unsupported(document: dict[str, object]) -> list[dict[str, str]]:
    """Return validated unsupported records from the classification."""
    value = document.get("unsupported")
    if not isinstance(value, list):
        raise TypeError("unsupported is not a list")
    records: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            raise TypeError("unsupported contains a non-object record")
        record = {key: item.get(key) for key in ("identifier", "rule", "detail")}
        if not all(isinstance(record[key], str) for key in record):
            raise ValueError("unsupported record is missing identifier, rule or detail")
        records.append({key: record[key] for key in record if isinstance(record[key], str)})
    return records


def _display_name(identifier: str) -> str:
    """Return the final identifier component in display form."""
    return identifier.rsplit(".", 1)[-1].replace("_", " ").title()


def generate_markdown() -> str:
    """Generate the current C11 characteristic and AD coverage page."""
    classification = _read_json(CLASSIFICATION_PATH)
    manifest = _read_json(MANIFEST_PATH)
    supported = _string_list(classification, "supported")
    unsupported = _unsupported(classification)
    manifest_files = manifest.get("files")
    if not isinstance(manifest_files, list):
        raise TypeError("manifest files is not a list")

    characteristic_supported = sorted(
        identifier for identifier in supported if identifier.startswith("org.bluetooth.characteristic.")
    )
    characteristic_unsupported = sorted(
        (record for record in unsupported if record["identifier"].startswith("org.bluetooth.characteristic.")),
        key=lambda record: record["identifier"],
    )
    ad_supported = sorted(identifier for identifier in supported if identifier.startswith("org.bluetooth.ad_type."))
    characteristic_total = len(characteristic_supported) + len(characteristic_unsupported)

    ad_total = sum(
        1
        for line in (REPOSITORY_ROOT / "bluetooth_sig" / "assigned_numbers" / "core" / "ad_types.yaml")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.lstrip().startswith("- value:")
    )

    grouped_unsupported: dict[str, list[dict[str, str]]] = defaultdict(list)
    for record in characteristic_unsupported:
        grouped_unsupported[record["rule"]].append(record)

    lines = [
        "# Current C11 Schema Coverage",
        "",
        "This page is generated from the canonical IR classification and manifest. It describes",
        "generated C11 coverage, not the archived Python runtime and not an implementation claim for",
        "service membership or profiles.",
        "",
        "## Summary",
        "",
        "| Area | Generated | Total attempted |",
        "| --- | ---: | ---: |",
        (
            f"| Characteristic codecs | {len(characteristic_supported)} "
            f"| {characteristic_total} ({len(characteristic_supported) / characteristic_total:.1%}) |"
        ),
        f"| Advertising Data payload codecs | {len(ad_supported)} | {ad_total} |",
        f"| Blocked characteristic documents | {len(characteristic_unsupported)} | {characteristic_total} |",
        "",
        "The characteristic total includes SIG GSS YAML and the supplementary characteristic documents",
        "under `tools/gss_ir/gss_supplement/`. A missing row is not silently treated as supported:",
        "`generated/errors.json` records the first unsupported normalisation rule for each identifier.",
        "",
        "## Generated characteristic codecs",
        "",
        "The following identifiers produce typed public `btsig_<name>` values and matching decode/encode",
        "functions in the generated build.",
        "",
        "| Name | Identifier |",
        "| --- | --- |",
    ]
    lines.extend(f"| {_display_name(identifier)} | `{identifier}` |" for identifier in characteristic_supported)

    lines.extend(
        [
            "",
            "## Characteristic blockers",
            "",
            "Counts are grouped by the first normalisation rule that prevents generation.",
            "",
            "| Rule | Count |",
            "| --- | ---: |",
        ]
    )
    for rule in sorted(grouped_unsupported):
        lines.append(f"| `{rule}` | {len(grouped_unsupported[rule])} |")

    lines.extend(["", "### Blocked identifiers", "", "| Identifier | Rule | Detail |", "| --- | --- | --- |"])
    for record in characteristic_unsupported:
        detail = record["detail"].replace("|", r"\|")
        lines.append(f"| `{record['identifier']}` | `{record['rule']}` | {detail} |")

    lines.extend(
        [
            "",
            "## Generated Advertising Data codecs",
            "",
            "Advertising coverage is separate from characteristic coverage. These assigned AD types have",
            "generated payload codecs, descriptors and typed values under `btsig/generated/ad/`.",
            "",
            "| Name | Identifier |",
            "| --- | --- |",
        ]
    )
    lines.extend(f"| {_display_name(identifier)} | `{identifier}` |" for identifier in ad_supported)
    lines.extend(
        [
            "",
            "## Not represented here",
            "",
            "- GATT service schema membership and `permitted_characteristics` tables are not generated.",
            "- A characteristic UUID name is available to the generator, but the public C API does not",
            "  dispatch a characteristic codec by UUID.",
            "- Profile, connection, controller and BLE stack behaviour is outside `btsig/`.",
            "",
            "Regenerate the sources and this page with:",
            "",
            "```bash",
            "python -m tools.gss_ir.generate tools/gss_ir/characteristics.json",
            "python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json",
            "python scripts/generate_char_service_list.py",
            "```",
            "",
            "Generation is deterministic. Inspect `generated/MANIFEST.json` for the canonical inputs and",
            "`generated/errors.json` for the complete blocker details.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    """Write the generated coverage reference."""
    try:
        output = generate_markdown()
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"Cannot generate coverage documentation: {error}") from error
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(output, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
