# Architectural decision records

These records apply to the C11 migration. ADR-001 to ADR-011 are superseded and are not
current implementation guidance.

## Current implementation status

As of 2026-12-15:

- ADR-012 to ADR-014 are implemented as the C11 build and generation architecture.
- ADR-015 is accepted as the product contract. Service membership tables and the membership
  helper are generated. Public UUID lookup returns the generated descriptor. Full characteristic
  coverage remains incomplete.
- ADR-016 remains proposed. Significant parts are implemented, but the decision has not been
  reviewed to accepted status.
- ADR-017 is accepted. Its iterator, parser, builder and selected generated AD payload codecs are
  implemented; the complete advertising scope remains open.

Point-in-time generated counts belong in the [coverage reference](../../reference/characteristics.md)
and `.tmp/plan.md`, not in ADR design text.

## ADR-012: C11 core and libm

**Status:** Accepted
**Date:** 2026-10-26
**Supersedes:** ADR-001, ADR-002, ADR-003, ADR-004, ADR-007 to ADR-011

### Decision

The supported runtime is one C11 static library, linked as `btsig::btsig`.

The codec needs concrete schema values, decimal and medical-float conversion, and a public ABI that
does not require a C++ runtime.

- The public API uses C structs and `btsig_error`.
- Wire, medical-float, IEEE-754 and scaled-value operations may link libm.
- Public headers support C and C++ linkage.
- Runtime C does not open a BLE connection or depend on a BLE stack.

### Consequences

- Callers manage memory and inspect a status value.
- Integer schema values retain integer member types; scaled and real values use `double`.
- A consumer does not require a C++ runtime.

### Rejected alternatives

- A C++ public core would introduce C++ types and runtime assumptions for every consumer.
- Python result objects would move the supported result model away from the C codec.
- Exposing only raw words would leave schema interpretation to each caller and create a second
  representation of the same value.

## ADR-013: One descriptor-driven codec

**Status:** Accepted
**Date:** 2026-10-26
**Supersedes:** ADR-003 and ADR-004

### Decision

One descriptor codec owns common wire traversal, conversion, range, sentinel and allowed-value
behaviour.

Characteristics share these operations, so the descriptor avoids copying the same validation and
conversion rules into each generated characteristic parser.

For each generated schema, the emitter writes:

- a public typed value;
- a `const` descriptor;
- a named decode wrapper;
- a named encode wrapper;
- a named sentinel encode wrapper when the schema declares a sentinel.

The typed member is the schema value. There is no parallel public raw member.

### Consequences

- Common validation is not copied into one handwritten parser per characteristic.
- A layout that the descriptor cannot express blocks generation.
- C static assertions bind generated layout, offsets and enum width to the descriptor contract.

### Rejected alternatives

- One handwritten parser per characteristic would duplicate common wire, range, scale and sentinel
  behaviour.
- C++ templates would move the shared parser away from the selected C11 runtime.

## ADR-014: SIG YAML, IR, then C

**Status:** Accepted
**Date:** 2026-10-26
**Supersedes:** ADR-006 and ADR-009

### Decision

`bluetooth_sig/` is read-only build-time input.

Runtime decoding must not depend on YAML availability, file-system access or a Python process. The IR
is the stable boundary between source interpretation and generated C.

The pipeline is:

```text
SIG and supplementary documents
  -> tools/gss_ir/sources
  -> normaliser
  -> canonical version-1 IR
  -> tools/gss_ir/emission
  -> C, CMake and Kconfig
```

Generation continues after an unsupported document and records the first failure in
`generated/errors.json`.

`tools/gss_ir/emit_cpp.py` keeps its historical module name but emits C.

### Consequences

- Runtime code does not parse YAML.
- A generated source must match regeneration.
- Source, IR and emitter defects are fixed at their owning stage.

### Rejected alternatives

- Interpreting YAML at runtime would add a parser and source-document dependency to C consumers.
- Emitting C++ classes would change the selected C11 ABI and descriptor-driven runtime.

## ADR-015: Schema serialisation boundary

**Status:** Accepted; implementation partial
**Date:** 2026-11-14
**Supersedes:** ADR-005 and ADR-008

### Decision

The complete target is:

1. a generated or approved replacement codec for every GSS characteristic;
2. named decode/encode entry points;
3. assigned 16-bit UUID and SIG-base 128-bit UUID dispatch to that codec;
4. explicit unknown-UUID failure;
5. GATT service UUID and permitted-characteristic schema output containing only fields present in
   those YAML sources.

The library does not invent fields, open a connection or implement a profile.

Transport, connection, profile and application service behaviour remain outside this library.

### Current implementation

- Named characteristic functions are generated for supported documents.
- Descriptors carry assigned UUIDs.
- Public characteristic UUID lookup returns the generated descriptor.
- Named GATT descriptor codecs and UUID lookup are generated from retained layouts.
- Service UUID name lookup is generated.
- Service UUID rows and permitted-characteristic membership tables are generated.
- A public helper accepts a service UUID and characteristic UUID when the membership
  table permits that pair.

### Consequence

Assigned-number presence does not imply characteristic codec coverage. Callers may select a
generated named API or look up the generated descriptor by UUID.

### Rejected alternatives

- Service membership output must not add mandatory/optional flags absent from the source YAML.
- Adding a second runtime would conflict with the C11 product.
- Expanding into profiles and connection management before the schema baseline would obscure the
  codec's source and validation contract.

## ADR-016: Typed public values over compact field rows

**Status:** Proposed; implementation partial
**Date:** 2026-11-14

### Proposed decision

- Public values use typed C members.
- Stored descriptors use compact field rows and concern payloads.
- Presence is a leading-field flag rule.
- Variant fields can share one member when the flag selects their wire representation.
- Repeat values use bounded array members.
- UUID values hold 16/32/128-bit values inline.

The proposal balances typed public values against flash data cost: callers receive fixed C value
types, while the stored field table pays for optional concerns only when they occur.

### Implemented evidence

The current code contains:

- compact `btsig_field_row` data and concern payloads;
- typed public values;
- inline UUID values;
- leading-field presence gates;
- homogeneous array support;
- static descriptor and field-row size checks.

### Open decision evidence

The ADR has not been changed to accepted. Complex field-value conditions, opcode-dependent
layouts, and wider repeat forms remain blocked or outside the general descriptor grammar.

### Rejected alternatives

- Normalising a received SIG-base UUID to 16 bits would lose the received wire width.
- A caller-supplied presence indicator could disagree with the flags word encoded alongside it.

## ADR-017: Advertising Data translation

**Status:** Accepted; implementation partial
**Date:** 2026-12-05

### Decision

Advertising Data is split into two concerns:

1. LTV framing and iteration;
2. payload translation through a generated schema descriptor.

The AD type assigned-number YAML defines the type value and name. Payload layouts come from
separately authored source documents because the SIG assigned-number repository does not provide
all payload layouts.

Controller reports, scanning state, PDU headers and cryptographic decryption are outside
translation. The Service Data AD type keeps its UUID prefix. A generated mapping
types the remainder when retained text defines a complete remainder layout.
Any other Service Data UUID leaves the remainder as opaque octets.

### Implemented evidence

- 16/32/128-bit UUID values;
- fixed and remaining-length AD payload fields;
- generated AD descriptors and registry;
- LTV iterator;
- bounded parsed advertisement API;
- allocation-free advertisement builder;
- Linux BlueZ scanner example.

### Remaining scope

- generated schemas for assigned AD types that still lack a complete schema-version-1 layout;
- remaining profile-defined AD payloads whose retained text is incomplete or Mesh;
- characteristic-schema reuse inside AD layouts, including Appearance;
- typed Service Data remainders whose retained mapping needs count-selected lists or Mesh;
- broader assigned-number and user documentation coverage.

### Rejected alternatives

- Reading payload layouts from the public assigned-number repository is insufficient because the
  assigned AD rows do not contain complete payload field layouts.
- One handwritten parser per AD type would duplicate framing and conversion logic.
- Reusing a characteristic codec by name alone is unsafe. Reuse requires the defining text to state
  that the AD value is that characteristic value.

## Current governing records

- [IR contract](https://github.com/RonanB96/bluetooth-sig-python/blob/main/tools/gss_ir/README.md)
- [Codec conflict register](codec-conflicts.md)
- [Coverage reference](../../reference/characteristics.md)
- Active execution plan: `.tmp/plan.md`

## Superseded records

ADR-001 to ADR-011 are superseded by this C11 decision set:

| Record | Historical subject | Continued by |
| --- | --- | --- |
| ADR-001 | Python characteristic discovery | ADR-014 |
| ADR-002 | Python registry synchronisation | ADR-012 |
| ADR-003 to ADR-004 | Python parser and validation composition | ADR-013 |
| ADR-005 and ADR-008 | Python API and BLE boundary | ADR-015 |
| ADR-006 and ADR-009 | Python-side specification loading | ADR-014 |
| ADR-007 | Python structured parse results | ADR-012 |
| ADR-010 and ADR-011 | Python singleton and lazy-export behaviour | ADR-012 and ADR-015 |
