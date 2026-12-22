# Advertising data supplement authoring

This directory contains the standalone payload layouts currently supported for
Core Specification Supplement 15 Advertising Data (AD) types. Assigned
`value` and `name` identity comes from
`bluetooth_sig/assigned_numbers/core/ad_types.yaml`. Do not put assigned
numbers, packet headers, scanning state, characteristic sources, or
profile-defined AD layouts here. Profile-defined layouts live in
`tools/gss_ir/ad_profile_supplement/`.

## Document identity

Name each document `org.bluetooth.ad_type.<id>.yaml`. The `ad_type` mapping
requires:

- `identifier`: the file stem, using the `org.bluetooth.ad_type.` prefix.
- `name`: the exact assigned-name value for one row in `ad_types.yaml`.
- `value`: the same row's 8-bit assigned value.
- `description`: a concise description of the value.
- `structure`: one or more fields in wire order.

The normaliser joins `value` to `ad_types.yaml` and requires `name` to match one
assigned name for that value. A shared assigned value is not an identity
shortcut: use the applicable Core Specification Supplement name and context.

Every retained YAML document is independently understandable. Its `ad_type`
description, `structure` fields, and `fields` tables state the complete public
meaning, wire width, order, raw domain, transform, sentinel, flag, and code
rules. Source comments provide citations only. Do not delegate meaning to a
characteristic, another Core Part, another profile, or an external prose
document.

For named flags or closed values, add a `fields` list next to `structure`.
Each `fields` item requires `name`, has an optional `description`, and contains
one `values` list. Each entry has exactly one of `bit` or `value`, plus a
description. Name only bits and values that the source defines. A reserved or
unlisted code must be represented by an exact rejected range or a complete
closed enumeration; do not describe it as an opaque valid value.

## Wire layout

Each `structure` entry has `field`, `type`, `size`, and `description`. Write
source layouts with these forms; a source form can intentionally remain
unsupported until the relevant normaliser or C-emitter stage lands:

- fixed integers: `uint8` through `uint128`, `sint8` through `sint32`, and
  supported sub-byte unsigned types;
- fixed flag words: `boolean`, `boolean[8]`, `boolean[16]`, `boolean[24]`, or
  `boolean[32]`;
- fixed homogeneous integer arrays when the element count is exact;
- variable counted Boolean-octet arrays using `boolean[]`;
- homogeneous UUID arrays using `uuid16[]`, `uuid32[]`, or `uuid128[]`;
- homogeneous `uint48[]` arrays of 6-octet addresses;
- `utf8s` only when the entire AD value is UTF-8 and its size rule is known;
- a trailing `uint8[n]` remainder after a fixed-width prefix, with `size: variable`;
- ordered scalar fields for a composite fixed-length value.

Write `size` in octets, except for a sub-byte integer where it is the bit
width. Keep fields in transmission order. Keep little-endian integer ordering
implicit in the IR wire type. Do not invent PDU length and AD type octets.

Use `uuid16`, `uuid32`, and `uuid128` for one UUID of the corresponding fixed
width. A UUID list uses the matching `[]` spelling and consumes the remaining
AD value as whole UUID elements. A value with a fixed prefix followed by opaque
octets keeps the prefix and the remainder as separate fields; the remainder is
the final field, has type `uint8[n]`, and has `size: variable`.

Put supported semantics in the field description in the normaliser's GSS
forms: `Allowed range is ...`, `Represented values: M = ..., d = ..., b = ...`,
and a recognised sentinel phrase. Define closed flags or codes under `fields`,
using `bit` or `value`. Give a cryptographic or opaque value its exact octet
width, semantic role, and complete wire-domain range. Do not invent named
values for its individual bit patterns.

## Source reference

Start each YAML file with a source comment naming the exact specification
version, Part, section, and table. The comment cites provenance; it must not
carry meaning absent from the document.

## ADV-04 inventory

The 16 fixed-layout documents are:

- `0x0A` Tx Power Level
- `0x0D` Class of Device
- `0x0E` Simple Pairing Hash C-192
- `0x0F` Simple Pairing Randomizer R-192
- `0x10` Security Manager TK Value
- `0x11` Security Manager Out of Band Flags
- `0x12` Peripheral Connection Interval Range
- `0x19` Appearance
- `0x1A` Advertising Interval
- `0x1B` LE Bluetooth Device Address
- `0x1C` LE Role
- `0x1D` Simple Pairing Hash C-256
- `0x1E` Simple Pairing Randomizer R-256
- `0x22` LE Secure Connections Confirmation Value
- `0x23` LE Secure Connections Random Value
- `0x32` Periodic Advertising Response Timing Information

`deferred-validation.json` records validation that remains deferred after the
wire layouts and public types have been authored:

| Value | Type | Deferred rule |
|---|---|---|
| `0x0D` | Class of Device | Validate minor and subminor codes against the selected major-device category. |
| `0x12` | Peripheral Connection Interval Range | When both values are configured, validate maximum against minimum. |
| `0x19` | Appearance | Validate membership in the complete assigned-value enumeration. |
| `0x32` | Periodic Advertising Response Timing Information | Expose the conditional ignored-field behaviour in the codec API. |

Deferred validation does not omit or weaken the wire layout. The YAML contains
the strict fields, packed slices, named codes and flags, transforms, sentinels,
and complete assigned-value enumeration. Conditional behaviour that needs more
than one field is also stated explicitly in the document description.

## ADV-05 inventory

The 13 UUID-bearing and payload-carrying documents are:

- `0x02` and `0x03` incomplete and complete 16-bit Service UUID lists
- `0x04` and `0x05` incomplete and complete 32-bit Service UUID lists
- `0x06` and `0x07` incomplete and complete 128-bit Service UUID lists
- `0x14`, `0x1F`, and `0x15` Service Solicitation UUID lists
- `0x16`, `0x20`, and `0x21` Service Data
- `0xFF` Manufacturer Specific Data

The Service Data documents keep the UUID and remainder as separate fields.
A complete remainder layout defined by retained profile text is mapped in
`tools/gss_ir/service_data_supplement/org.bluetooth.service.<slug>.yaml`. A Service Data
UUID with no such file keeps the remainder opaque. Manufacturer Specific Data keeps the Company
Identifier Code and remainder separate. UUID-list and UUID-prefix documents
use the corresponding `uuid16`, `uuid32`, or `uuid128` source type; opaque
remainders use `uint8[n]`.

## Address, URI, feature and ACAD inventory

The remaining Core Supplement documents with complete layouts in this directory are:

- `0x17` Public Target Address
- `0x18` Random Target Address
- `0x24` URI
- `0x27` LE Supported Features
- `0x28` Channel Map Update Indication

## Tail and flag inventory

The remaining three generated source documents are:

- `0x01` Flags
- `0x08` Shortened Local Name
- `0x09` Complete Local Name

Flags use a bounded Boolean-octet array with named public bits. Local Names use
the remaining AD value as UTF-8 and validate encoded text.

## Other exclusions

Do not add a document when its complete value is:

- variable-length without a complete element or remainder rule, including
  feature lists;
- selected from alternative widths by content or context;
- profile-defined or defined only by another Part or service;
- encrypted or otherwise requires a key, nonce, authentication, or decryption;
- dependent on PDU extended headers, controller state, scanning, or placement;

Core Specification Supplement 15 Part A Flags (1.3) uses `boolean[]`; named
bits are public constants while present extension bits remain raw. Local Names
(1.2) use `utf8s` and are capped by the one-structure AD value bound. Generated
Local Name codecs reject malformed UTF-8.

`Advertising Interval - long` (1.15) selects `uint24` or `uint32`; schema
version 1 has no exact alternative-width selector. BIGInfo (1.21) is a packed
controller structure whose retained Core text is a figure rather than a field
table. Broadcast_Code (1.22) has conflicting string and 128-bit
representations. Encrypted Data (1.23) has a variable encrypted payload and is
excluded from translation of cryptography. Device ID shares value `0x10` with
`Security Manager TK Value`; dispatch is by assigned value, so this directory
keeps the Core Supplement TK layout. Values `0x25`, `0x26`, `0x33`, and `0x34`
remain without a complete schema-version-1 layout. Mesh values `0x29`, `0x2A`,
and `0x2B` stay out of scope.

## Validation and generation

ADV-05 UUID lists and fixed UUID fields normalise through ordinary integer wire
types plus a separate UUID semantic annotation. Manufacturer Specific Data and
Service Data use the existing remainder-octet array pattern. This directory
remains the only owner of AD payload layouts.

Run the focused AD source and normalisation tests:

```bash
python -m pytest tests/unit/tools/gss_ir/sources/test_ad_types.py \
  tests/unit/tools/gss_ir/sources/test_gss.py \
  tests/unit/tools/gss_ir/normalise/test_ad_type.py \
  tests/unit/tools/gss_ir/normalise/test_source_paths.py \
  tests/integration/tools/gss_ir/test_ad_supplement.py -q
```

Regenerate the canonical IR, then run the Python quality gate:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
./scripts/lint.sh --all
```

Do not edit `generated/`, `btsig/generated/`, or `bluetooth_sig/`.
