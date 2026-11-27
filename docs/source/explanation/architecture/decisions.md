# Architectural Decision Records

These records describe the codec as it is built. A known characteristic, or an assigned UUID, plus bytes, returns the value the schema defines. Encode is the reverse.

ADR-001 to ADR-011 described the former Python runtime. That package is under `archived/python-lib/`. Those records are superseded by ADR-012.

## ADR-012: C11 core and libm

**Accepted** | Proposed | Rejected | Superseded | Deprecated

**Date**: 2026-10-26

**Supersedes**: ADR-001, ADR-002, ADR-003, ADR-004, ADR-007, ADR-008, ADR-009, ADR-010, ADR-011

### Context

The codec has to stay small, express each characteristic value as a concrete C type, and perform IEEE-11073 and decimal scaling without a C++ runtime.

### Decision

One C11 static library, `btsig::btsig`, assembled from `btsig/modules/{types,schema,wire,codec}` and `btsig/generated/`; each directory has its own `CMakeLists.txt`. `btsig::btsig` links libm on non-Windows. Embedded means C11 with libm.

The member is the schema value (ADR-013). No second raw view. Scale is `raw * coefficient * 10^decimal_exponent * 2^binary_exponent` in `codec.c`. IEEE-11073 uses `isnan`, `isinf`, and `fabs` in `medfloat.c`. +∞, −∞, and NaN stay those values. NRes and reserved return `BTSIG_OUT_OF_RANGE`. A sentinel returns `BTSIG_NOT_KNOWN` or `BTSIG_NOT_VALID`.

A call returns `btsig_error`. `btsig_status` is `BTSIG_OK`, `BTSIG_INSUFFICIENT_DATA`, `BTSIG_LENGTH_MISMATCH`, `BTSIG_UNKNOWN_UUID`, `BTSIG_OUT_OF_RANGE`, `BTSIG_BUFFER_TOO_SMALL`, `BTSIG_INVALID_ARGUMENT`, `BTSIG_NOT_KNOWN`, or `BTSIG_NOT_VALID` (`btsig/modules/types/include/btsig/types/status.h`). Public headers wrap the API in `extern "C"`.

### Consequences

#### Positive

- **POS-001**: One C11 dialect for the core. Callers link C objects and libm.
- **POS-002**: Each failure is a status value with the field name and the bytes involved.
- **POS-003**: A C++ caller can include the C headers. The core does not require the C++ standard library.

#### Negative

- **NEG-001**: `double` is the scaled and real value type. Integer wire values that are not scaled stay integers.
- **NEG-002**: libm is a link dependency of `btsig_wire` and `btsig_codec`.
- **NEG-003**: Status codes replace exceptions. Callers check `btsig_error.status`.

### Alternatives Considered

#### C++ core

- **ALT-001**: **Description**: Characteristic types, `std::expected`, and spans in C++ headers.
- **ALT-002**: **Rejection Reason**: The core is C11 and libm. Those C++ headers are removed.

#### Python objects as the codec result

- **ALT-003**: **Description**: Parse into Python structs at the centre of the library.
- **ALT-004**: **Rejection Reason**: The codec result is a C struct and a `btsig_error`. A Python binding is outside the baseline (ADR-015).

#### Store the raw wire word and leave the scale to the caller

- **ALT-019**: **Description**: Keep scaled and real fields as raw integers or bit patterns. Apply the SIG formula in an optional helper.
- **ALT-020**: **Rejection Reason**: The codec must return the value the schema defines. A raw member is not that value and adds a second interpretation of the same field.

### Implementation Notes

- **IMP-001**: C standard 11, extensions off, for the wire, codec, and characteristic targets.
- **IMP-002**: Compile with `-Wall -Wextra -Wpedantic -Werror -Wshadow -Wundef` through `btsig::warnings`.

### References

- **REF-001**: ADR-013 for the descriptor and generated struct.
- **REF-002**: ADR-015 for what this library includes.

## ADR-013: One descriptor-driven codec

**Accepted** | Proposed | Rejected | Superseded | Deprecated

**Date**: 2026-10-26

**Supersedes**: ADR-003, ADR-004

### Context

Characteristics share wire widths, ranges, sentinels, units, and the same scale formula. A separate parser class per characteristic duplicates that logic.

### Decision

One codec reads a `btsig_characteristic_descriptor` (`descriptor.h`, `BTSIG_SCHEMA_VERSION` 1). A field row holds ranges, a flag mask, offsets, the wire type, the value kind, and the scale integers. It holds no pointers. Names, units, sentinels, and allowed values are addressed from the characteristic descriptor. The emitter writes a struct, a `const` descriptor, and `btsig_decode_<name>` / `btsig_encode_<name>` (`emit_cpp.py`). Those functions call `btsig_codec_decode` / `btsig_codec_encode` with `sizeof` the struct. Generated units `_Static_assert` schema version, size, offsets, and enum width.

| Schema | Member | Failure |
|---|---|---|
| Unscaled integer | That integer | Out of range |
| Scaled decimal | `double` in the YAML unit | Sentinel → `BTSIG_NOT_KNOWN` or `BTSIG_NOT_VALID`; else out of range |
| `medfloat16`, `medfloat32` | `double` = mantissa × 10^exponent. ±∞ and NaN stay those values | NRes and reserved → `BTSIG_OUT_OF_RANGE` |
| `float32` | `double` | IEEE-754 non-finite values |
| UTF-8 | `uint16_t size` + `uint8_t data[capacity]` | Octet count above capacity. `capacity` is the schema maximum, or 512 if none |
| Enum or flags | C enum | Code or bit outside the schema |

Source precedence, deferred validation and known mapping conflicts are defined in the
[codec conflict register](codec-conflicts.md).

### Consequences

#### Positive

- **POS-004**: Wire rules live in one codec. A generated characteristic adds data and a typed struct.
- **POS-005**: Field tables do not embed pointers.
- **POS-006**: The C type of each member is fixed when the source is generated. The static asserts check size and offset.

#### Negative

- **NEG-004**: A layout the descriptor cannot express needs a handwritten codec (ADR-014).
- **NEG-005**: The emitter module is still named `tools.gss_ir.emit_cpp`. It writes C and deletes a stale `.hpp` or `.cpp` for that characteristic.

### Alternatives Considered

#### One hand-written parser per characteristic

- **ALT-005**: **Description**: Each characteristic implements its own decode and encode.
- **ALT-006**: **Rejection Reason**: Shared wire, range, sentinel, and scale behaviour would be copied into every characteristic.

#### C++ templates as the shared parser

- **ALT-007**: **Description**: A template per wire type, composed into each characteristic.
- **ALT-008**: **Rejection Reason**: The shared parser is the C codec and a descriptor table (ADR-012).

### Implementation Notes

- **IMP-003**: `btsig_value_kind` selects the member width the codec reads and writes: `uint8`, `uint16`, `uint32`, `uint64`, `sint8`, `sint16`, `sint32`, `double`, or UTF-8.
- **IMP-004**: Packed unsigned fields (`uint1` through `uint7`) carry their bit width in the wire tag and use a shared least-significant-bit-first codec. A UTF-8 field is the tail of the value.
- Homogeneous integer arrays keep the element's wire type. Their generated C member contains a `uint16_t count` and a typed `data` array. A trailing array takes its count from the remaining whole elements; a prefix supplies the count when more fields can follow. On encode, the array count must agree with its prefix.
- UTF-8 and variable-length arrays use the same ownership rule: the decoded struct owns inline storage up to the field's maximum. A short value still reserves the full capacity in RAM, but the caller can reuse the receive buffer immediately. A build-time storage cap for memory-constrained devices is deferred to a future Kconfig option. Such a cap must preserve the SIG wire limit and report insufficient storage if a valid value does not fit.
- **IMP-016**: A flags word can contain named integer or enumeration slices. Each slice records its bit offset and width, shares the preceding flags word, and adds no wire octets. The flags member holds only its named flag bits; there is no parallel raw member.

### References

- **REF-003**: `tools/gss_ir/README.md` for the IR fields the emitter stores in the descriptor.
- **REF-004**: ADR-014 for generation and overrides.

## ADR-014: SIG YAML, IR, then C

**Accepted** | Proposed | Rejected | Superseded | Deprecated

**Date**: 2026-10-26

**Supersedes**: ADR-006, ADR-009

### Context

Assigned numbers and GATT Specification Supplement YAML are the source for characteristic layout. The codec must not parse YAML when it decodes a value.

### Decision

`tools/gss_ir/sources/` is the only reader of the `bluetooth_sig` submodule. The normaliser writes canonical IR at schema version 1. `python -m tools.gss_ir.generate` writes that IR for every characteristic that is not listed in `tools/gss_ir/characteristics.json`. That file is the blacklist. A characteristic the normaliser cannot express is recorded in `generated/errors.json`, and generation continues (`tools/gss_ir/generate.py`).

`python -m tools.gss_ir.emit_cpp` reads the IR only and writes `btsig/generated/<name>/`. CMake adds those sources to `btsig::btsig`. Characteristics the SIG repository lacks come from `tools/gss_ir/gss_supplement/`. The configure step stops when `btsig/generated/` has no characteristic sources.
The IR retains characteristic and field descriptions so generated public headers can document the API without reading YAML.

### Consequences

#### Positive

- **POS-007**: Specification YAML stays in the submodule. The codec sees C tables.
- **POS-008**: The blacklist is an explicit list of identifiers. An empty list attempts every characteristic.
- **POS-009**: A characteristic that cannot be normalised does not stop generation of the others. The error file names it.

#### Negative

- **NEG-006**: Full characteristic coverage is unfinished while `generated/errors.json` lists characteristics and while identifiers remain on the blacklist without an override. Service schema generation is a separate baseline epic (ADR-015).
- **NEG-007**: An override for a characteristic that also has GSS YAML is reported when generation runs (`tools/gss_ir/sources/overrides.py`). The override still replaces the generated codec.

### Alternatives Considered

#### Interpret YAML in the codec

- **ALT-009**: **Description**: Load GSS YAML on first use and interpret it at decode time.
- **ALT-010**: **Rejection Reason**: The running codec is C and reads a descriptor compiled into the library.

#### Generate C++ classes from the IR

- **ALT-011**: **Description**: Emit a class per characteristic with a C++ value type.
- **ALT-012**: **Rejection Reason**: The emitter writes a C struct, a C descriptor, and C functions (ADR-012, ADR-013).

### Implementation Notes

- **IMP-005**: Regenerate with `python -m tools.gss_ir.generate tools/gss_ir/characteristics.json` and `python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json`.
- **IMP-006**: Generated sources are formatted with `clang-format-18` and `btsig/.clang-format`.
- **IMP-007**: IR schema version stays 1 until this development line is released. The emitter rejects any other version.

### References

- **REF-005**: `tools/gss_ir/README.md` for the IR contract.
- **REF-006**: ADR-015 for the coverage goal.

## ADR-015: Schema serialisation boundary and coverage baseline

**Accepted** | Proposed | Rejected | Superseded | Deprecated

**Date**: 2026-11-14

**Supersedes**: ADR-005, ADR-008

### Context

The codec resolves a known characteristic or an assigned UUID and applies that characteristic's schema. It does not invent fields the schema does not contain.

### Decision

1. Every GSS characteristic has a generated or override codec. Decode and encode use the named functions or an assigned UUID (16-bit, or the 128-bit SIG base form of that UUID). Any other UUID returns `BTSIG_UNKNOWN_UUID`. There is no public lookup yet.
2. Emit `service_uuids.yaml` as `uuid`, `name`, and `id`, and each `*_permitted_characteristics.yaml` as the characteristic ids it lists. Add nothing those files do not contain.

The library does not open a connection.

### Consequences

#### Positive

- **POS-010**: Coverage is every GSS characteristic, by name and by assigned UUID, plus the service YAML fields that exist.
- **POS-011**: One C ABI for embedded and host callers. Embedded means C11 with libm.
- **POS-012**: Overrides are the exception. The schema stays the source.

#### Negative

- **NEG-008**: Advertising, profiles, and connection handling are outside this codec.
- **NEG-009**: Ten generated characteristic names are also listed in `generated/errors.json`.
- **NEG-010**: Service YAML tables are not emitted yet. Characteristic coverage is unfinished while `generated/errors.json` has rows that are not approved overrides.

### Alternatives Considered

#### Characteristics only; defer services

- **ALT-013**: **Description**: Add mandatory or optional flags, or other membership rules, that the service YAML does not contain.
- **ALT-014**: **Rejection Reason**: The codec emits the schema fields. It does not add fields the schema does not define.

#### Grow the C core to advertising, profiles, and a Python API before coverage is complete

- **ALT-015**: **Description**: Rebuild the former Python feature set beside the codec first.
- **ALT-016**: **Rejection Reason**: Those features are deferred until the characteristic and service baseline is met.

#### Make the archived Python package the supported API

- **ALT-017**: **Description**: Restore `bluetooth_sig` as the interface and keep the C codec internal.
- **ALT-018**: **Rejection Reason**: The supported library is the C codec. A Python binding is deferred.

### Implementation Notes

- **IMP-012**: Characteristic coverage is complete when `btsig::btsig` contains a generated codec or an override of the same directory name for every GSS characteristic.
- **IMP-013**: `generated/errors.json` and `tools/gss_ir/characteristics.json` list characteristics still outside that set. An empty blacklist means generation attempts every characteristic.
- **IMP-014**: Service output is complete when every `service_uuids.yaml` entry and every `*_permitted_characteristics.yaml` file has a generated table of the fields that file contains.
- **IMP-015**: Build-time Python under `tools/gss_ir/` reads SIG YAML. Runtime C under `btsig/` does not parse YAML.

### References

- **REF-007**: ADR-012, ADR-013, and ADR-014 for the characteristic codec.
- **REF-008**: `archived/python-lib/` for the former Python package.
- **REF-009**: `.tmp/plan.md` for the remaining coverage execution table.

## ADR-016: Typed public structs over a compact field table

Accepted | **Proposed** | Rejected | Superseded | Deprecated

**Date**: 2026-11-14

### Context

The public API must be type safe, while the generated field table stays small data. 162 generated field rows use these concerns: name 162, range 144, unit 73, scale 72, sentinels 27, utf8 19, bit slice 16, allowed 12, flag mask 11. About 253 of roughly 260 "Present if" conditions test one flag bit. Nine characteristics have arrays or variable length.

### Decision

1. Each characteristic has its own struct with real member types and typed decode and encode functions. No caller-visible `int64_t` intermediate.
2. The internal table holds a small base row per field. Optional concerns (unit, scale, sentinels, allowed values, UTF-8, bit slice, flag mask, presence, repeat) are paid for only by the fields that use them. The generator is the only writer.
3. Presence is a flag rule: flags field index, set or clear, mask. Conditions on a field value or on another characteristic stay overrides.
4. Repeat is a kind (`TO_END`, `COUNTED`) plus `element_max`. Opcode-dependent control-point layouts stay overrides.
5. Encode writes an optional field only when the flags word in the struct says it is present. In `heart_rate_measurement`, bit 0 selects between an 8-bit and a 16-bit rate field, so presence cannot be a separate caller input. Checked against all 41 characteristics that contain "Present if": 36 gate conditional fields on bits of the leading `Flags` or `Presence Flags` field (`recipe_parameters` among them also has a two-bit form and a Cooking Process Type condition, which stay an override). Four test the CGM Feature `E2E-CRC Supported` bit and one tests the Field Selector value; those five stay overrides under decision 3.
6. UUID types are `btsig_uuid16`, `btsig_uuid128`, `btsig_uuid_kind` and `btsig_uuid`, where `btsig_uuid` holds its bytes inline (`kind` plus `union { uint16_t u16; uint8_t u128[16]; }`), with no pointers. A 16-bit UUID is exactly 2 octets and a 128-bit UUID exactly 16 (Core 6.3, Vol 3 Part B, 2.5.4). The Characteristic Value is little-endian unless the characteristic specification defines otherwise (Core 6.3, Vol 3 Part G, 2.4), so UUID octets are read and written least significant octet first.
7. UUID decode keeps the wire size (2 or 16 octets as received). `btsig_uuid_equal` expands a 16-bit UUID onto the Bluetooth_Base_UUID `00000000-0000-1000-8000-00805F9B34FB` before comparing.

### Consequences

- **POS-013**: Callers see typed members. The table cost scales with the concerns each field uses.
- **NEG-011**: Layout becomes a cursor walk once presence lands, so `layout.c` and `decode.c` change substantially and decode cost is unmeasured.
- **NEG-012**: Prose "Present if bit N of Flags" must be parsed; any unrecognised form must fail loudly.
- **NEG-013**: Presence alone unblocks little. With "0 or N" sizes accepted, 1 of the 21 `fixed_size` characteristics generates; 16 then fail on an absent range and 4 on mutually exclusive variant fields that share a name.
- **NEG-014**: Decided: a field with no stated range has no range check beyond its wire type, handled by the generator without overrides. Mutually exclusive variant fields are derived by the generator: fields gated on the same flags bit with value 0 and value 1 pair by position, and each pair becomes one member whose unit, wire type and range follow the flag. Names must match after removing the final parenthetical, else generation fails. All 6 corpus cases pass. After decode an absent member is zero-filled and the flags word is the validity indicator.
- **NEG-015**: UUID octets follow the `uint16` and `uint128` Data Types that `object_type.yaml` names for `gatt_uuid`, which are little-endian (Core 6.3, Vol 1, Part E, 2.9). The 128-bit octets are stored in wire order. No Core example gives a UUID byte sequence, so `tests/integration/btsig/modules/codec/uuid_probe.c` fixes the 0x180D vector (`0D 18`) from that rule.

### Alternatives Considered

- **ALT-019**: **Description**: Normalise decoded UUIDs to 16 bits when they sit on the SIG base. **Rejection Reason**: Loses the received wire size.
- **ALT-020**: **Description**: A caller-supplied presence indicator decides what encode writes. **Rejection Reason**: Can disagree with the flags word that is also on the wire.

### References

- **REF-010**: `.tmp/plan.md`, Story E.

## Superseded records

ADR-001 to ADR-011 are **Superseded** by ADR-012. They described the Python runtime and are not the codec contract.

| Record | Subject | Continued by |
| --- | --- | --- |
| ADR-001 | Registry discovery of Python characteristic classes | ADR-014 |
| ADR-002 | Double-checked locking for that registry | ADR-012 |
| ADR-003 | Python template composition | ADR-013 |
| ADR-004 | Declarative validation on Python characteristic classes | ADR-013 |
| ADR-005 | No BLE stack inside the Python package | ADR-015 |
| ADR-006 | `bluetooth_sig` git submodule as the specification source | ADR-014 |
| ADR-007 | `msgspec` structs for parse results | ADR-012 |
| ADR-008 | Four progressive Python API levels | ADR-015 |
| ADR-009 | Lazy YAML load in the Python process | ADR-014 |
| ADR-010 | Singleton translator and registries | ADR-012 |
| ADR-011 | Lazy Python module exports | ADR-015 |
