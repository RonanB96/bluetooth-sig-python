# Codec conflicts and deferred validation

## Current policy

SIG YAML context governs current codec mappings. Differences with retained specification text
remain recorded here; they do not trigger changes to generation. Existing generated
interpretations remain in place where the YAML itself is inconsistent.

RFU bit validation and UTF-8 content validation are deferred. Declared reserved bit spans remain
available for application-specific use, and UTF-8 members retain their octets without content
validation. No additional Unicode library or custom UTF-8 checks are required by the current policy.

Existing wire-width, range, enumeration, flag-mask and octet-capacity checks remain active.
Any RFU or UTF-8 validation enhancement requires an explicit opt-in design decision.

Permissive serialisation does not establish Bluetooth-compliant transmission. Core Specification
6.3, Volume 1, Part E, Section 2.4.1 requires senders to set RFU fields to zero and receivers to
ignore those fields; it separately prohibits sending RFU enumeration values. The retained source
is `.tmp/sig-specs/txt/core-specification-6-3_spec.txt`, lines 7550-7551.

## Conflict register

### KC-001: UTF-8 content validation

- **Status:** Deferred validation.
- **Affected:** Generated UTF-8 characteristics.
- **Current behaviour:** Decode and encode accept octets within the declared capacity, including
  malformed UTF-8. The assessment reproduces acceptance of the overlong sequence `C0 AF`.
- **Source:** Core Specification 6.3, Volume 1, Part E, Section 2.9.3 defines `utf8s` as UTF-8 text.
  This establishes the representation without assigning validation to a particular software layer.
- **Resolution evidence:** An approved opt-in validation contract, including malformed sequences,
  valid boundary encodings and preservation of the default octet-copying behaviour.

### KC-002: Non-zero RFU bit spans

- **Status:** Deferred validation; permissive behaviour retained.
- **Affected:** Alert Category ID Bit Mask, Alert Status, Battery Critical Status, Blood Pressure
  Feature, CSC Feature, Descriptor Value Changed Flags, Glucose Feature, LN Feature and RSC Feature.
- **Current behaviour:** Reserved span members preserve non-zero bits through decode and encode.
- **Source conflict:** Core Specification 6.3, Volume 1, Part E, Section 2.4.1 requires zero on
  transmission. Running Speed and Cadence Service 1.0.1, Section 3.2 states this explicitly for
  RSC Feature (`.tmp/sig-specs/txt/running-speed-and-cadence-service_spec.txt`, line 394).
- **Resolution evidence:** An approved opt-in send-validation contract that preserves permissive
  defaults and receive-side acceptance of RFU fields.

### KC-003: RFU singleton enumeration codes

- **Status:** Deferred classification and validation.
- **Affected:** Heart Rate Control Point, Temperature Type and Cycling Power Feature.
- **Current behaviour:** Code zero is emitted as an enumeration constant and accepted by both
  codecs; other RFU code ranges are excluded from their accepted enumerations.
  Cycling Power Feature similarly emits and accepts the discrete reserved code `0b11` in
  its Distributed System Support slice, while rejecting values above that slice's two-bit width.
- **Sources:** GATT Specification Supplement v9, Sections 3.111.1 and 3.218.1 mark zero RFU.
  Core Specification 6.3, Volume 1, Part E, Section 2.4.1 prohibits sending RFU enumeration values.
  Cycling Power Feature YAML, lines 91-100, and supplementary GATT Specification Supplement
  v9, Section 3.64.1 (retained text lines 6010-6016), define its reserved code.
- **Resolution evidence:** An approved distinction between named valid codes and reserved codes,
  with explicit receive and opt-in send-validation policies.

### KC-004: High Voltage resolution and transform

- **Status:** Unresolved source conflict; current YAML transform retained.
- **Affected:** High Voltage.
- **Current behaviour:** Binary exponent `+6` produces 64 V steps and a raw maximum of 4096.
  Raw 64 decodes to 4096 V; encoding 1 V produces zero.
- **Sources:** [High Voltage YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.high_voltage.yaml)
  and GATT Specification Supplement v9, Section 3.119 both state `1/64 V` resolution while
  specifying `b = 6`. The stated maximum is 262143.97 V.
- **Resolution evidence:** Authoritative clarification of the exponent and upper boundary,
  a recorded transformation owner, and independent encode/decode vectors. An exponent of `-6`
  agrees with the stated resolution but remains an unapproved correction.

### KC-005: Fixed String wire lengths

- **Status:** Unresolved source conflict; current YAML prose interpretation retained.
- **Affected:** Fixed String 8, 16, 24, 36 and 64.
- **Current behaviour:** Each codec accepts zero through its maximum octet count and emits only
  the counted octets; a one-character value produces one octet.
- **Sources:** [Fixed String 16 YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.fixed_string_16.yaml)
  describes a variable-length maximum but declares `utf8s{16}` with size 16. GATT Specification
  Supplement v9, Sections 3.96-3.100 describe fixed octet lengths. Core Specification 6.3,
  Volume 1, Part E, Section 2.9.3 requires the first unused octet of `utf8s{N}` to be zero.
- **Resolution evidence:** Authoritative source/version precedence, followed by independent
  checks of wire extent, text length, termination and maximum-length values.

### KC-006: Power upper boundary

- **Status:** Unresolved source-version conflict; current YAML retained.
- **Affected:** Power and Power Specification.
- **Current behaviour:** `0xFFFFFE` is not-valid, and the ordinary maximum is 1677721.3 W.
- **Sources:** [Power YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.power.yaml)
  defines that boundary and sentinel. GATT Specification Supplement v9, Section 3.172 instead
  defines 1677721.4 W as the maximum and only `0xFFFFFF` as not-known.
- **Resolution evidence:** An authoritative revision or erratum establishing the boundary and
  sentinel meanings, with vectors for `0xFFFFFD`, `0xFFFFFE` and `0xFFFFFF`.

### KC-007: Referenced status enumeration tables

- **Status:** Deferred type-mapping gap.
- **Affected:** Contact Status 8 and Pushbutton Status 8.
- **Current behaviour:** All twelve status members are `uint8_t`; their shared named enumeration
  tables are absent from IR. Both characteristics pass all 256 one-octet packing/round-trip cases.
- **Sources:** [Contact Status 8 YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.contact_status_8.yaml)
  and [Pushbutton Status 8 YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.pushbutton_status_8.yaml)
  reference shared tables through field descriptions. The normaliser currently matches tables
  by the structure field name.
- **Resolution evidence:** Reference-target resolution in the normaliser, shared generated
  enumerations and unchanged exhaustive packing results.

### KC-008: Sentinel value representation

- **Status:** Resolved. Characteristic-level status plus typed field schema values.
- **Affected:** Characteristics with not-known, not-valid, not-configured, or or-greater sentinels,
  including compound values.
- **Current behaviour:** Single-field sentinel decode returns the matching status and leaves the
  value unchanged. Compound decode stores each field schema value, including a declared special,
  and still returns the sentinel status. Sentinel encode accepts that status and writes the YAML
  sentinel from the generated table. `value` may be `NULL` only when every field declares the same
  meaning. Mixed members keep known values and put the schema special in each unknown field. A
  compound schema whose other fields stay measurements still takes the typed value on sentinel
  encode. Compound schemas that share one meaning still encode mixed unknown/known fields on the
  measurement path, for example Temperature Range unknown minimum with a known maximum.
- **Source:** [ADR-013](decisions.md) specifies sentinel-as-error behaviour. The YAML defines
  the special values, including an unknown year in Date of Birth.
- **Resolution evidence:** Date of Birth unknown year with a known day, and Temperature Range
  unknown minimum with a known maximum, round-trip through the public status without a parallel
  raw member.

### KC-009: Voltage endpoint meanings

- **Status:** Deferred semantic representation decision.
- **Affected:** Voltage, Voltage Specification and Relative Value in a Voltage Range.
- **Current behaviour:** Numeric bounds and scaling are represented; endpoint inequality
  qualifiers are absent. Encoding 1200 V is rejected by the ordinary range check.
- **Source:** [Voltage YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.voltage.yaml)
  says endpoint values represent minimum-or-lower and maximum-or-higher.
- **Resolution evidence:** An approved mapping of endpoint meanings into the value/API contract.
  The source does not explicitly prescribe automatic encode clamping.

### KC-010: Temperature Type dangling table reference

- **Status:** Source defect; the characteristic is rejected until the source is corrected.
- **Affected:** Temperature Type.
- **Current behaviour:** Normalisation reports `missing value table` and emits no codec.
- **Source:** [Temperature Type YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.temperature_type.yaml)
  references `temperature_text_description`. The only definition under `fields` is named
  `Temperature Type Description`, so the reference names no definition. Matching the two by
  similarity would be a guess.
- **Resolution evidence:** A corrected reference in the SIG YAML, or an approved explicit
  source-grounded mapping rule.

### KC-011: Descriptor Value Changed Flags bit 5

- **Status:** Unresolved source conflict; Table 3.16 retained.
- **Affected:** Descriptor Value Changed.
- **Current behaviour:** Flags bits 5–15 are a reserved span. Bits 1–4 are the change indicators.
- **Sources:** Environmental Sensing Service 1.0.1, Table 3.16 marks bits 5–15 Reserved for Future
  Use (`.tmp/sig-specs/txt/environmental-sensing-service-1-0-1_spec.txt`, lines 865-866). Section
  3.2.1.1 states that bits 1 to 5 identify the changed descriptors and gives bit 5 no assignment
  (same file, line 871).
- **Resolution evidence:** An erratum or later adopted text that assigns bit 5 or corrects the
  prose range, plus matching encode and decode vectors.

### KC-012: Track Position and Track Duration resolution

- **Status:** Unresolved source gap; integer raw values retained.
- **Affected:** Track Position and Track Duration.
- **Current behaviour:** Both codecs store and round-trip the signed 32-bit integer. No `M`/`d`/`b`
  transform is applied, so a raw value of 100 is the integer 100, not 1.00 second.
- **Sources:** Media Control Service 1.0.1 Sections 3.6 and 3.7 state 0.01-second resolution
  (`.tmp/sig-specs/txt/media-control-service-1-0-1_spec.txt`, lines 620 and 641). The authored
  supplement YAML repeats that sentence and declares `sint32` without represented-value factors.
- **Resolution evidence:** An authored transform matching the stated resolution, plus encode and
  decode vectors that distinguish raw ticks from seconds.

### KC-013: Glucose Measurement flag-dependent units

- **Status:** Unresolved; the characteristic stays unsupported.
- **Affected:** Glucose Measurement, Glucose Measurement Context and Enhanced Intermediate Cuff
  Pressure.
- **Current behaviour:** Normalisation reports `unit reference names more than one unit` and emits
  no codec.
- **Sources:** [Glucose Measurement YAML](../../../../bluetooth_sig/gss/org.bluetooth.characteristic.glucose_measurement.yaml)
  names `org.bluetooth.unit.mass_density.kilogram_per_liter` when Flags bit 2 is 0 and
  `org.bluetooth.unit.mass_density.mole_per_litre` when that bit is 1. Glucose Measurement Context
  Medication names `org.bluetooth.unit.mass.kilogram` or `org.bluetooth.unit.volume.litre`
  depending on Flags bit 5. Enhanced Intermediate Cuff Pressure names millimetre of mercury and
  pascal on one field. Assigned Numbers list neither glucose mass-density identifier. The codec
  does not pick one unit.
- **Resolution evidence:** A recorded unit for each Flags value, assigned-number entries for any
  missing identifiers, and vectors for both Flags settings.

### KC-014: Gated packed sub-byte fields

- **Status:** Codec gap; Glucose Measurement Context stays unsupported.
- **Affected:** Glucose Measurement Context Tester-Health, and Glucose Measurement
  Type-Sample Location if units were resolved first.
- **Current behaviour:** Nested `uint4` members that are optional fail with
  `a sub-byte field cannot be gated`. Packed optional octets are not emitted.
- **Sources:** Glucose Service YAML nested Type-Sample Location and Tester-Health tables.
  CGM Feature Type-Sample Location is always present and is supported.
- **Resolution evidence:** A codec path that can omit a packed nibble group when the leading
  flags bit is clear, with encode and decode vectors for both presence states.

### KC-015: Nested table names after parenthetical stripping

- **Status:** Unresolved name collision; the characteristics stay unsupported.
- **Affected:** Enhanced Blood Pressure Measurement and Fitness Machine Control Point.
- **Current behaviour:** Nested tables whose names differ only by a parenthetical suffix collapse
  to one identifier and fail as a duplicate nested structure.
- **Sources:** Enhanced Blood Pressure YAML tables `Blood Pressure Measurement Compound Value
  (mmHg)` and `(kPa)`. Fitness Machine Control Point supplement tables `Targeted Time Array
  (Two Heart Rate Zones)` and the three- and five-zone variants.
- **Resolution evidence:** Distinct IR member names that keep the parenthetical discriminator,
  without guessing a unit or zone count.

### KC-016: Appearance AD characteristic reuse

- **Status:** Unresolved source gap; Appearance AD keeps its standalone layout.
- **Affected:** Appearance advertising data type `0x19`.
- **Current behaviour:** The generated Appearance AD codec uses the authored AD enumeration.
- **Sources:** Core Specification Supplement 15 Part A 1.12.1 states that the Appearance AD
  value shall be the same as the Appearance characteristic. The retained GSS tree has no
  Appearance characteristic document to reuse.
- **Resolution evidence:** An Appearance characteristic source whose descriptor matches the
  AD value, plus encode and decode vectors that use that shared layout.

### KC-017: Advertising Interval - long width selection

- **Status:** Codec gap; the type stays untranslated.
- **Affected:** Advertising Interval - long `0x2F`.
- **Current behaviour:** No generated AD codec. The payload stays raw.
- **Sources:** Core Specification Supplement 15 Part A 1.15 Table 1.16 defines the value as
  `uint24` or `uint32`.
- **Resolution evidence:** A schema rule that selects the wire width from the AD value length,
  with vectors for both widths.

### KC-018: Broadcast_Code AD representation

- **Status:** Unresolved source conflict; the type stays untranslated.
- **Affected:** Broadcast_Code `0x2D`.
- **Current behaviour:** No generated AD codec. The payload stays raw.
- **Sources:** Core Specification Supplement 15 Part A 1.22 says the value contains the string
  format of Broadcast_Code. Core Specification 6.3 Volume 3 Part C 3.2.6 represents
  Broadcast_Code as a UI string of 4 to 16 UTF-8 octets or as a 128-bit value on other levels.
- **Resolution evidence:** One authoritative AD wire representation and matching vectors.

### KC-019: BIGInfo packed figure

- **Status:** Incomplete retained layout; the type stays untranslated.
- **Affected:** BIGInfo `0x2C`.
- **Current behaviour:** No generated AD codec. The payload stays raw.
- **Sources:** Core Specification Supplement 15 Part A 1.21 defers to Core Specification 6.3
  Volume 6 Part B 4.4.6.11 Figure 4.40. The retained text gives the 33-octet and 57-octet
  lengths and field meanings, and does not extract the figure bit packing.
- **Resolution evidence:** A complete field table with bit offsets taken from the figure,
  including encrypted and unencrypted lengths.

### KC-020: Broadcast_Name length bounds

- **Status:** Deferred validation; the UTF-8 wire layout is generated.
- **Affected:** Broadcast_Name `0x30`.
- **Current behaviour:** The generated codec accepts any AD-length UTF-8 value.
- **Sources:** Public Broadcast Profile 1.0.2 section 5.1.1 Table 5.1 defines a UTF-8 string
  of 4 to 32 octets for transmission and requires a scanner to accept up to 128 octets.
- **Resolution evidence:** Transmit and receive length checks that keep those two bounds
  distinct, with vectors at 3, 4, 32, 33 and 128 octets.

### KC-021: Channel Map Update Indication RFU bits

- **Status:** Deferred validation; the five-octet ChM layout is generated.
- **Affected:** Channel Map Update Indication `0x28`.
- **Current behaviour:** Each ChM octet accepts `0` through `255`.
- **Sources:** Core Specification 6.3 Volume 6 Part B 2.3.3.1 states that ChM bits 37, 38
  and 39 are reserved for future use. Core Specification Supplement 15 Part A 1.20 Table
  1.21 sizes ChM as octets 0-4.
- **Resolution evidence:** An opt-in check that those three bits are zero on transmit,
  with receive vectors that preserve non-zero RFU bits.

## Verification gaps

The assessment has no matching characteristic definitions in the retained GATT Specification
Supplement v9 text for:

- Acceleration Detection Status
- Contact Status 8
- Cooking Temperature
- Door/Window Status
- Humidity 8
- Illuminance 16
- Percentage 8 Steps
- Pushbutton Status 8

Their YAML-to-IR, generated-code and compiled behaviour checks do not establish independent
characteristic-specific textual verification. Resolution requires the relevant authoritative
definitions and source-qualified vectors.

Body Composition Feature, Cycling Power Feature and Weight Scale Feature have matching full code
tables in supplementary GATT Specification Supplement v9 (Sections 3.33.1, 3.64.1 and 3.251.1).
That document describes itself as not a Bluetooth specification (retained text lines 19-21).
Retained adopted Body Composition Service 1.0.1, Cycling Power Service 1.1.1 and Weight Scale
Service 1.0.1 confirm relevant spans or selected meanings, and refer full code definitions elsewhere.
The generated mappings and compiled vectors verify YAML and supplementary text agreement;
independent adopted-text verification of the complete code tables remains a gap.
