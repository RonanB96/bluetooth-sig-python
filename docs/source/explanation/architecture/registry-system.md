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
| `assigned_numbers/uuids/service_class.yaml` | SDP class IDs; not a GATT service table |
| `tools/gss_ir/service_data_supplement/org.bluetooth.service.*.yaml` | Service Data remainder layouts that retained profile text fully defines |
| `tools/gss_ir/descriptor_supplement/org.bluetooth.descriptor.*.yaml` | GATT descriptor layouts that retained Core, GSS, or profile text fully defines |
| `assigned_numbers/uuids/descriptors.yaml` | Assigned GATT descriptor UUIDs |

`tools/gss_ir/sources/` is the only production source-reader boundary. Characteristic,
advertising-data, Service Data remainder, and GATT descriptor normalisation write canonical IR, a
manifest, a classification and an error list. Characteristic, advertising-data, Service Data
remainder, and GATT descriptor emission read that IR and do not inspect YAML. Assigned-numbers and
service-membership emission call their own normalisers, which read YAML through
`tools/gss_ir/sources/`.

| Area | Owner |
| --- | --- |
| Source parsing and normalisation | `tools/gss_ir/sources/`, `tools/gss_ir/normalise/`, `tools/gss_ir/assigned_numbers/`, `tools/gss_ir/service_membership/`, `tools/gss_ir/service_data/`, and `tools/gss_ir/descriptors/` |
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
`btsig/characteristic_uuids/characteristic_uuids.h` returns the generated characteristic
descriptor for an assigned UUID.
`btsig/service_data/service_data.h` returns the remainder descriptor for a Service Data UUID
when a remainder IR document exists; other UUIDs stay `BTSIG_UNKNOWN_UUID` and the remainder
stays opaque octets.
`btsig/descriptors/descriptors.h` returns the generated GATT descriptor codec for a retained
descriptor UUID; other UUIDs stay `BTSIG_UNKNOWN_UUID`.
`btsig/service_membership/service_membership.h` checks a service UUID and characteristic UUID
against generated membership tables. Those tables contain only identifiers present in the source
lists. They do not add mandatory or optional flags.
