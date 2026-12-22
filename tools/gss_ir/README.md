# GSS IR v1 Contract

This package is the build-time contract between Bluetooth SIG GSS normalisation and C table
generation for the `btsig/` library. Runtime C does not import it.

## Authority and boundaries

- Read-only SIG YAML is the build-time source of truth. Only `tools/gss_ir/sources/` reads it.
- `schema_version` remains 1 until this development line is released. `v1.py` rejects every other version.
- The normaliser joins layout data with assigned numbers. The emitter reads IR only and writes C.
- Generated headers include Doxygen comments from the characteristic and field descriptions in the IR.
- API comments describe the operation, parameter purposes, result, and partial-output warning.
- Shared buffer conventions, error fields, and status meanings are documented in `btsig/types/status.h`.
- Runtime code does not import this package.

## Version and canonical JSON

`schema_version` stays the integer `1` until this development line is released.
A decoder must reject every other value with `unsupported_version`. Fields added
while this line is in development stay on version 1.

Canonical JSON is compact UTF-8 emitted in `msgspec.Struct` declaration order, uses JSON integers for all
numeric contract values, omits fields at their declared defaults, and has no trailing whitespace. Transforms
avoid binary floating ambiguity:

```text
decoded = raw * coefficient * 10^decimal_exponent * 2^binary_exponent
```

`decode_ir(..., require_canonical=True)` rejects semantically valid but differently formatted JSON.
`encode_json_schema()` provides a generated interoperability schema; typed decode plus semantic
validation remains authoritative for cross-field invariants.

## Document

A document has `schema_version`, `identifier`, a 16-bit `uuid`, the source `description`,
`provenance` (`source_path`, `source_identifier`), and one or more scalar `fields`.
`kind` is `characteristic`, `ad_type`, `service_data_remainder`, or `gatt_descriptor`. Each field has a
`snake_case` `name`, its source `description`, an integer
`wire_type` (`uint8`, `uint16`, `uint24`, `uint32`, `uint48`, `uint64`, `sint8`, `sint16`, `sint24`,
`sint32`, `boolean8`, `boolean16`, `boolean24`, `boolean32`, `medfloat16`, `medfloat32`, `float32`),
raw `minimum` and `maximum`, an optional `transform`, an optional `unit`, and `sentinels`.
GSS `boolean[N]` and `int16` are stored as those enumerator names. `medfloat16`, `medfloat32`, and
`float32` keep the little-endian bit pattern in `minimum`/`maximum`; the generated member is the
decoded `double`. A boolean or real field with no numeric range uses every bit pattern of its width.
`utf8s` and `utf8s{N}` are wire type `utf8`. `utf8_capacity` stores the octet maximum: `N` for `utf8s{N}`, or the high end of a size range starting at 0. A `variable` size with no maximum omits it, and the generated array bound is the 512-octet ATT value limit (Core Specification v5.4, Vol 3, Part F, 3.2.9). The wire image is the text octets, from 0 through that maximum. The field is the whole characteristic value. The generated member is one counted value: `size` plus `data[capacity]`. Sub-byte `uint1`, `uint2`, and `uint3` are packed from bit 0 of the first octet, least significant bit first. A GSS value table of discrete codes sets `value_set` to `enumeration` and stores each code in `enumerators`. A table of named bits sets `value_set` to `flags`; each enumerator is the mask `1 << bit`. A reserved or RFU run stays out of that enumeration and is stored as the smallest unsigned integer that holds it. The generated member is a C `enum`. A flags member is unsigned and wide enough for every named bit. A closed code set stays a signed enumeration when every code fits in `int`. The enumeration is wider than the wire field. C11 gives an `enum` no underlying type. The generated source `_Static_assert`s that `sizeof` the enumeration is 4, and the build does not pass `-fshort-enums`. The descriptor still records the wire width. A code outside the enumerators, or a flags value with a bit outside the mask, is out of range. Named multi-bit groups share the flags wire word through `bit_offset` and `bit_width`; they add no wire octets. `gatt_uuid` (size `2 or 16`) is wire type `gatt_uuid`. It is either the whole characteristic value or the last field after preceding fields such as Flags. The remaining length selects a 16-bit or a 128-bit UUID, and any other remaining length is `BTSIG_LENGTH_MISMATCH`. The generated member is a `btsig_uuid` (`btsig/types/uuid.h`): a kind plus the UUID bytes, with `u128` in wire order (least significant octet first).

Homogeneous arrays of signed or unsigned 8-, 16- and 32-bit integers, and of `uint48`, retain the element wire type. The C member owns its `data` array and `count` measures elements. A trailing array uses the remaining whole elements; a fixed-count array or a count-prefixed array uses a stated count and can precede another field. Arrays of records remain unsupported.
Packed groups use local enumeration codes or an explicit unsigned integer range. Named sub-bits
use local flag masks. Spans fit the preceding unsigned flags word and cannot overlap each other
or its named flag bits. The flags member contains only those named bits; every slice has its own
member. Enumeration members retain their existing C storage width, independently of the source
bit width. Packed-word encode validates the complete value before writing output; decode validates
before populating members. Source conflicts and deferred validation remain in the
[codec conflict register](../../docs/source/explanation/architecture/codec-conflicts.md).
An absent transform means coefficient 1, decimal exponent 0, and binary exponent 0. A sentinel
meaning is `not_known`, `not_valid`, `not_configured`, `or_greater`, or `not_available`. Referenced characteristics are resolved
during normalisation when the complete source structure can be copied without an unresolved layout.

`v1.schema.json` is the frozen JSON Schema. Typed decode plus `validate_ir` remains authoritative for
cross-field invariants. Contract tests use neutral schema objects. Source-backed golden IR is produced
by the normaliser from SIG YAML.
