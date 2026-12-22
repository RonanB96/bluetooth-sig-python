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
| `assigned_numbers/profiles_and_services/**/*permitted_characteristics.yaml` | Generated permitted-characteristic membership tables |
| Battery Service 1.1 Table 3.1 | Generated Battery Service membership list; Battery Service has no permitted-characteristics YAML |
| `assigned_numbers/uuids/service_class.yaml` | SDP class IDs; not a GATT service table |

`tools/gss_ir/sources/` is the only production source-reader boundary. Characteristic
normalisation writes canonical IR, a manifest, a classification and an error list.
Characteristic emission reads that IR and does not inspect SIG YAML. Assigned-numbers and
service-membership emission call their own normalisers, which read YAML through
`tools/gss_ir/sources/`.

| Area | Owner |
| --- | --- |
| Source parsing and normalisation | `tools/gss_ir/sources/`, `tools/gss_ir/normalise/`, `tools/gss_ir/assigned_numbers/`, and `tools/gss_ir/service_membership/` |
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

`btsig/assigned_numbers/assigned_numbers.h` exposes name lookup from generated tables.
`btsig/service_membership/service_membership.h` checks a service UUID and characteristic UUID
against generated membership tables. Those tables contain only identifiers present in the source
lists. They do not add mandatory or optional flags.
