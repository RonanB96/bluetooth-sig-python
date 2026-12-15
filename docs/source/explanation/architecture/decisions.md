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

- **NEG-008**: Profiles and connection handling are outside this codec. Advertising data translation is ADR-017.
- **NEG-009**: Ten generated characteristic names are also listed in `generated/errors.json`.
- **NEG-010**: Service YAML tables are not emitted yet. Characteristic coverage is unfinished while `generated/errors.json` has rows that are not approved overrides.

### Alternatives Considered

#### Characteristics only; defer services

- **ALT-013**: **Description**: Add mandatory or optional flags, or other membership rules, that the service YAML does not contain.
- **ALT-014**: **Rejection Reason**: The codec emits the schema fields. It does not add fields the schema does not define.

#### Grow the C core to profiles and a Python API before coverage is complete

- **ALT-015**: **Description**: Rebuild the former Python feature set beside the codec first. Advertising data translation is ADR-017.
- **ALT-016**: **Rejection Reason**: Profiles and a Python API are deferred until the characteristic and service baseline is met. Advertising data translation is ADR-017.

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

## ADR-017: Advertising data translation

**Accepted** | Proposed | Rejected | Superseded | Deprecated

**Date**: 2026-12-05

### Context

The advertising ticket text called this record ADR-016. That number is already ADR-016, "Typed public structs over a compact field table".

Each of the 52 entries in `bluetooth_sig/assigned_numbers/core/ad_types.yaml` has the keys `value`, `name`, and `reference`.

The public repository root lists `MSC_tool_styles`, `assigned_numbers`, `dp`, `gss`, and `.gitignore` ([bluetooth-SIG/public src/main](https://bitbucket.org/bluetooth-SIG/public/src/main/)). `assigned_numbers` lists `company_identifiers`, `core`, `mesh`, `profiles_and_services`, `service_discovery`, and `uuids` ([assigned_numbers](https://bitbucket.org/bluetooth-SIG/public/src/main/assigned_numbers/)). `assigned_numbers/core` lists assigned-number YAML files, including `ad_types.yaml` ([assigned_numbers/core](https://bitbucket.org/bluetooth-SIG/public/src/main/assigned_numbers/core/)). Those three listings contain no advertising payload layout directory.

Part A of `.tmp/sig-specs/txt/core-specification-supplement-15_spec.txt` defines the data types for Extended Inquiry Response, Advertising Data, Scan Response Data, Additional Controller Advertising Data, and OOB data blocks (Part A, "1. Data Types definitions and formats"). Format text in Part A, 1.1 (Table 1.2), 1.11 (Table 1.12), 1.12 (Table 1.13), and 1.23 (Table 1.22) is prose. Table 1.1 is the permitted-usage table. Section 1.22 points the Broadcast_Code format at Core Vol 3, Part C, Section 3.2.6.

The copies read under `.tmp/adv-research/` do not emit an advertising payload codec. `zephyr_data.c` (`bt_data_parse`, `bt_data_serialize`), `nimble_adv.c` (`ble_hs_adv_parse_fields`, `ble_hs_adv_set_fields`), `bluez_ad.c` (`bt_ad_add_data`, `type_reject_list`), `btstack_ad_parser.c` (`ad_iterator_init`, `ad_iterator_next`), and `wireshark_bthci_cmd.c` (`dissect_eir_ad_data`) are C functions in those files.

`btstack_data_types.py` writes data-type constants scraped from a SIG page. `ws_gen_bt.py` writes UUID and company-identifier strings from assigned-number YAML.

### Decision

1. Translation covers the bytes of one AD structure, to a typed value and back, and splits a payload into length, type, and value structures. `bt_data_parse` (`.tmp/adv-research/zephyr_data.c`), `ad_iterator_next` (`.tmp/adv-research/btstack_ad_parser.c`), and `dissect_eir_ad_data` (`.tmp/adv-research/wireshark_bthci_cmd.c`) each read a length octet, a type octet, and the following value. Advertising state, scanning, and PDU headers are outside this translation. Placement in Table 1.1 (Part A, Table 1.1, "Permitted usages for data types") is outside. Decryption of Encrypted Data is outside; Part A, 1.23.3 defines CCM over the Payload and MIC.
2. Layout YAML belongs in `tools/gss_ir/ad_supplement/`. The assigned value, name, and reference stay in `ad_types.yaml`.
3. A layout reuses a characteristic codec where the specification states that the AD value is that characteristic value. Part A, 1.12 states: "This value shall be the same as the Appearance characteristic, as defined in [Vol 3] Part C, Section 12.2." Table 1.13 gives the format `«Appearance» uint16`.
4. Service Data is the service UUID plus the remainder octets. Table 1.12 says the first value contains the service UUID and that any remainder contains additional service data (Part A, 1.11).
5. Advertising-data documents stay on IR schema version 1. `kind` and `ad_type` are optional fields. Canonical encoding omits them for a characteristic, and `validate_ir` still requires that document to use the characteristic identifier prefix and a 16-bit `uuid`. An advertising-data document has no characteristic UUID. Its identity is the 8-bit `ad_type`. The result when an AD type is absent, and the flash size of assigned-number tables, stay undecided.

### Consequences

#### Positive

- **POS-014**: An AD structure has a typed value. Assigned-number rows stay `value`, `name`, and `reference` (`bluetooth_sig/assigned_numbers/core/ad_types.yaml`).
- **POS-015**: Appearance follows the characteristic value named in Part A, 1.12. Another AD type reuses a characteristic codec when its own text states that its value is that characteristic value.

#### Negative

- **NEG-016**: Table 1.1 placement is outside the translation. The Optional, once-only, and reserved-context marks in that table are not part of encode or decode.
- **NEG-017**: The Service Data remainder stays octets (Table 1.12). The service UUID does not select a characteristic codec in this record.
- **NEG-018**: Encrypted Data decryption is outside the translation. Part A, 1.23.3 still defines CCM for the Payload and MIC.

### Alternatives Considered

#### Read payload layouts from the public repository

- **ALT-021**: **Description**: Take AD field layouts from [bluetooth-SIG/public](https://bitbucket.org/bluetooth-SIG/public/src/main/).
- **ALT-022**: **Rejection Reason**: Those listings name `MSC_tool_styles`, `assigned_numbers`, `dp`, `gss`, and assigned-number YAML, including `ad_types.yaml`. The repository description names Assigned Numbers, the GATT Specification Supplement, and Device Properties. Local `ad_types.yaml` entries have the keys `value`, `name`, and `reference`.

#### One hand-written parser per AD type

- **ALT-023**: **Description**: Decode each AD type in its own function, as the copies under `.tmp/adv-research/` do.
- **ALT-024**: **Rejection Reason**: Those copies do not emit a payload codec from a layout. This record places layouts in YAML under `tools/gss_ir/ad_supplement/`, beside the supplement YAML named in ADR-014.

#### Reuse a characteristic codec whenever the names match

- **ALT-025**: **Description**: Embed a characteristic codec for every AD type that shares a name with a characteristic.
- **ALT-026**: **Rejection Reason**: Reuse follows a specification statement that the AD value is the characteristic value. Part A, 1.12 is that statement for Appearance.

### Implementation Notes

- **IMP-017**: The IR schema stays version 1. `tools/gss_ir/v1.py` `ContractStruct` sets `omit_defaults=True`, so a characteristic document does not gain `kind` or `ad_type` bytes. The result when an AD type is absent, and the flash size of assigned-number tables, stay undecided.
- **IMP-018**: `bluetooth_sig/` stays the assigned-number source. AD field layouts belong in `tools/gss_ir/ad_supplement/`; emitted sources belong in `btsig/generated/ad/`, separate from characteristic output. Reusable normalisation, descriptor, layout, wire and codec helpers stay shared.
- **IMP-019**: The MVP advertising API exposes an LTV iterator, descriptor-based payload decode, aggregate parsing and caller-owned building. A generated AD registry selects supported AD documents. Unsupported assigned AD values return `BTSIG_UNKNOWN_AD_TYPE`; assigned names are emitted as a separate generated API that shares only common UUID primitives.
- **IMP-020**: Fixed advertising UUID fields are distinct from the whole-value `gatt_uuid` characteristic field. Their IR retains the ordinary `uint16`, `uint32`, or `uint128` wire type and adds a separate `uuid_kind` semantic annotation. The emitter uses that annotation only for the public `btsig_uuid16`, `btsig_uuid32`, or `btsig_uuid128` member type; the runtime descriptor and wire layer remain generic. Service Data uses a fixed UUID prefix followed by an unbounded octet array limited by the 254-octet AD value bound.

### References

- **REF-011**: ADR-014 for SIG YAML, IR, then C. ADR-015 for the characteristic and service boundary.
- **REF-012**: `.tmp/sig-specs/txt/core-specification-supplement-15_spec.txt`, Part A, sections 1 and 1.11 to 1.12 and 1.23.
- **REF-013**: `.tmp/plan.md` for the advertising stories.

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
