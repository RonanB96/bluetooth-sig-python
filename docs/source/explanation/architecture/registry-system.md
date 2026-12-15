# Build-time source registries

The C runtime does not read YAML. `bluetooth_sig/` is a read-only build-time submodule.

| Source | Current use |
| --- | --- |
| `gss/org.bluetooth.characteristic.*.yaml` | Characteristic layout and field semantics |
| `assigned_numbers/uuids/characteristic_uuids.yaml` | Characteristic assigned UUIDs |
| `assigned_numbers/uuids/units.yaml` | Unit assigned identifiers |
| `assigned_numbers/uuids/service_uuids.yaml` | Generated service UUID name lookup |
| `assigned_numbers/core/ad_types.yaml` | AD assigned types and identifiers |
| `company_identifiers/*.yaml` | Generated company name lookup |
| `assigned_numbers/core/appearance_values.yaml` | Generated Appearance name lookup |
| `assigned_numbers/profiles_and_services/**/*permitted_characteristics.yaml` | Source exists; service membership output is not generated |
| `assigned_numbers/uuids/service_class.yaml` | SDP class IDs; not a GATT service table |

`tools/gss_ir/sources/` is the only production source-reader boundary. Normalisation writes
canonical IR, a manifest, a classification and an error list. Emission reads IR; it does not inspect
SIG YAML.

| Area | Owner |
| --- | --- |
| Source parsing and normalisation | `tools/gss_ir/sources/` and `tools/gss_ir/normalise/` |
| Canonical IR contract | `tools/gss_ir/v1.py` and `tools/gss_ir/README.md` |
| C/CMake/Kconfig emission | `tools/gss_ir/emission/` |
| Generated C | `btsig/generated/`, never hand-edited |
| Unsupported first failures | `generated/errors.json` |

## Failure model

Normalisation continues after a document fails. `generated/errors.json` records:

- the identifier;
- the source path;
- the first unsupported rule;
- the diagnostic detail.

This makes partial coverage explicit at build time. A caller must not infer support from the
existence of an assigned UUID alone.

## Assigned names versus service schemas

`btsig/assigned_numbers/assigned_numbers.h` exposes name lookup from generated tables. This is
different from generating a GATT service schema, required/optional membership or profile-specific
behaviour. The latter remains incomplete.
