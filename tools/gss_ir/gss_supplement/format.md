# GSS characteristic YAML

This file is the authoring guide for characteristic YAML. It states how to write a file that matches the Bluetooth SIG source table. It does not describe the normaliser, the IR, the generator, the codec, or whether a given YAML currently parses or builds. Those tools consume the YAML later. A tool failure is not a reason to omit, truncate, or rewrite a field the source states.

Write a new characteristic by copying the nearest file in `bluetooth_sig/gss/` and replacing the names, types, sizes, and sentences with the source specification.

## Rules

1. **Source table is the layout.** Field names, types, sizes, enumerations, flags, ranges, units, special values, and presence come from the defining GATT service value section, or from Core Specification 6.3 when Core defines the characteristic. Do not use `core-specification-amended-*`.
2. **Complete or flag.** The YAML holds the whole wire layout the source gives. A file that drops, invents, or substitutes a field, type, size, or presence rule so that only part of the table is represented is wrong. Prefer no YAML and a research note over a partial YAML.
3. **Write forms are defaults, not a closed set of allowed characteristics.** Use **Write** when there is no twin. Use an **Exception** when the source matches that same wire case. When the source uses a type, size, or column set that already appears in an Exception or in `bluetooth_sig/gss/`, reuse that spelling. Do not invent a nearby Core type that changes the wire encoding.
4. **Existing files** record other wording already in `bluetooth_sig/gss/`. Leave those lines in place. Do not invent them for a new table.
5. **Flag only when the source gives no closed field layout** under the rules above: runtime concatenation with no Aggregate field table, Mesh Proxy/Provisioning PDU as the value, organization-specific or server-defined opaque parameter with no field table, or a characteristic absent from Core 6.3 and defined only in amended Core. An octet sequence with no inner GATT fields is the Octet sequence Exception, not a flag. Assigned Numbers naming the UUID is not a field table.
6. **Do not flag** because the normaliser, IR, generator, or tests reject the YAML; because the description opening uses a verb outside the GSS majority; because an enumeration lives in Assigned Numbers; or because a size, type, or control-point column set is uncommon. Write the table; leave tool support for later. A source that defines one element completely and states that the element repeats a variable number of times is a closed layout: use the homogeneous-array or repeated-element Exceptions below. Do not flag solely because the repetition count is variable.

A description opening that differs from the GSS majority does not block the YAML when the structure table is complete.

## File

- SIG file: `bluetooth_sig/gss/<identifier>.yaml`, with the same Bluetooth SIG copyright comment as the other files in that directory.
- Supplement, for a characteristic the SIG YAML set does not contain: `tools/gss_ir/gss_supplement/<identifier>.yaml`

```text
# Supplement: the SIG GSS repository has no document for this characteristic.
# Source: <document>, <section>.
```

`<identifier>` is `org.bluetooth.characteristic.<slug>`. One top key: `characteristic`.

## characteristic

Keys, in this order:

1. `identifier`
2. `name`
3. `description`
4. `size_in_bits` — `true` when the characteristic value is a bit-packed layout (`contact_status_8`, Uncertainty, and the packed-field Write form)
5. `structure` — field order of the source table. When the source defines a separate read table and a separate write table, use `structures` instead, as in the Read and write layouts Exception, and do not also write `structure`.
6. `fields` — when a field has a value table or a bit table

## description

Folded scalar (`|-`). Opening, then any further sentences from the source, then the structure line.

### Opening

1. If a GSS twin exists, keep its opening form and replace the name and subject.
2. If the source is Core, a service, or a profile, use that text’s opening wording. Verbs already used in source text include `contains`, `defines`, `exposes`, `is used to store`, `is used to notify`, `is used to hold`, `is used to represent`, `is used to enable`, `is used to send`, and `is used to indicate`. Write the sentence the source uses; do not rewrite it to one of the GSS majority verbs.
3. If the source has no characteristic description sentence, use a **Write** form below that matches the kind of characteristic.

The structure line is:

```text
The structure of this characteristic is defined below.
```

Keep `\RefRef{...}`, `\autoref{...}`, `\url{...}`, and other source markup in the sentences between the opening and the structure line.

An enumeration held in Assigned Numbers is a field cross-reference or `\RefRef{assigned_numbers}`, as other GSS files do. Do not omit the YAML because the category list lives outside the service section.

### Write (when the source has no opening)

Measured or stored value:

```text
The <Name> characteristic is used to represent <subject>.
The structure of this characteristic is defined below.
```

Control point or procedure:

```text
The <Name> characteristic is used to enable <procedure>.
The structure of this characteristic is defined below.
```

Value sent while a measurement is in progress:

```text
The <Name> characteristic is used to send <subject>.
The structure of this characteristic is defined below.
```

Status:

```text
The <Name> characteristic is used to indicate <subject>.
The structure of this characteristic is defined below.
```

### Existing files

Other openings and structure lines already in `bluetooth_sig/gss/`:

```text
The <Name> characteristic represents <subject>.
The <Name> is used to enable <procedure>.
This characteristic is used to represent <subject>.
The <Name> characteristic is the list of <subject>.
The <Name> characteristic allows clients to <action>.
The structure of this characteristic is defined below
The structure of this characteristic is defined in the following table.
```

`record_access_control_point` omits the word `characteristic`. `udi_for_medical_devices` starts with `This characteristic`. `preferred_units` uses `is the list`. `recipe_control` uses `allows clients`. `event_statistics` has no full stop. The table line is `acceleration_3D`, `acceleration_detection_status`, `contact_status_8`, `door_window_status`, `humidity_8`, `illuminance_16`, `precise_acceleration_3D`, and `pushbutton_status_8`. `percentage_8_steps` ends on a `\begin{itemize}` and has no structure line.

Supplements already in this directory open with `contains`, `is used to expose`, `is used to reflect`, or `value is`. Those are valid when the source uses them.

## structure

### Write

```yaml
- field: <Field name>
  type: <type>
  size: "<octets>"
  description: |-
    <line>
    <line>
```

Keys in that order. One line of description may be a plain scalar. Quote a fixed octet count. An optional field is `0 or <octets>`. A UTF-8 string is `size: variable`.

### type

Write the type the source table names. Core Specification 6.3, Volume 1, Part E, Section 2.9 names are preferred when the table uses them. The number in `uint#` and `sint#` is a bit count; any width the source table names is allowed. Non-Core spellings in the list below are only for the cases documented under **type** and Exceptions:

```text
uint8 uint16 uint24 uint32 uint48 uint64 uint128
sint8 sint16 sint24 sint32
boolean
boolean[8] boolean[16] boolean[24] boolean[32] boolean[64]
medfloat16 medfloat32
utf8s utf8s\{8\} utf8s\{16\} utf8s\{24\} utf8s\{36\} utf8s\{64\}
struct
gatt_uuid
signed_magnitude32
uint8[n] uint16[n] uint32[n]
uint16 [1-256]
sint16 [0–9]
```

Keep the source spelling, and describe what changes on the wire. An integer width or a legacy alias does not introduce a new encoding. An array count, a length limit, a presence condition, or an operation selector changes the layout, not the type of its fields or elements.

Homogeneous arrays of a Core integer type reuse the GSS spellings above when the source is an array of that type. Keep the source's fixed count, range (`[1-256]`, `[0–9]`), or count reference (`[Count]`, `[n]`). State whether the count comes from a preceding field or from the remaining value length. See [Homogeneous integer array](#homogeneous-integer-array).

`sint#` is two’s-complement. The value is stored little-endian in the smallest number of octets that hold it, and `size` is that octet count (Section 2.9). `uint16` is `size: "2"`. `uint48` is `size: "6"`. `uint128` is `size: "16"` (Database Hash, Core Volume 3, Part G, Table 7.8).

`boolean` is one truth value: 0 is false and 1 is true (Section 2.9.1). Use bare `boolean` and `size: "1"` for a standalone Boolean field stored in one octet. When the source gives a `uint8` enumeration instead, keep that type and record any prohibited remainder the source states.

`boolean[n]` is an array of n bits packed from the least significant bit (Section 2.9.2). Named flags are bits within that array; use the source width, such as `boolean[64]` for a 64-bit Features field. A fixed `boolean[8]` flag field uses `size: "1"`. For variable feature fields, keep the source Size cell and state the [feature bitfield length rule](#variable-length-feature-bitfields).

`medfloat16` and `medfloat32` use the ISO/IEEE 11073-20601 decimal floating-point encoding. `float32` uses the IEEE 754 binary floating-point encoding. Keep the source type; the encodings are distinct even when the fields have the same size.

`utf8s{N}` is a fixed N-octet representation, with a zero in the first unused octet when the string is shorter (Section 2.9.3). The YAML spells this `utf8s\{N\}`. Keep the fixed representation distinct from variable `utf8s` with a maximum length of N octets.

`struct` refers to a layout given separately (Section 2.9.3). For a nested characteristic, use its octet size (`"7"` Date Time, `"1"` Day of Week, `"2"` Voltage). For a packed record, give its subfields in `fields`; for a sequence of records, also state the repetition rule.

`gatt_uuid` is a UUID format name used by service specifications (Object Transfer Service 1.0, Section 3.2.3.1; Environmental Sensing Service 1.0.1, Table 3.14). Use `size: 2 or 16` and state that the field length selects a 16-bit UUID (`uint16`) or a 128-bit UUID (`uint128`). This applies whether the UUID is the whole value or the trailing field of a layout whose preceding fields determine where the UUID begins.

When the source states a signed integer encoded as signed magnitude, write that encoding. Do not use `sint#` for it: `sint#` is two’s-complement and would change the wire value. See Exceptions, signed magnitude.

A stated numeric range includes both ends (Section 2.8).

`RFU` and `Reserved for future use` are the same term (Section 2.4.1). Write the words the source table uses. In a new file use `Reserved for Future Use` or `All other values are prohibited.` `Prohibited` and `Reserved for Future Use` are different sentences; use the source table’s word.

Inside a packed field, `data_type` is `uint1`, `uint2`, `uint3`, `uint4`, `uint8`, `uint12`, `uint16`, `uint32`, `sint16`, `medfloat16`, or `boolean[8]`. `uint4[2]` and `boolean[8][3]` occur in existing CGM and cycling-power fields. Use the bit width the source bit table names.

### size

A new fixed field uses a quoted octet count. An optional field gated by Flags uses `0 or <octets>`. A variable-length UTF-8 string uses `size: variable` unless the source states a different spelling. For a fixed-width UTF-8 field, keep the source's type and size spellings.

When the source table states another size spelling, write that spelling. Do not replace it with a fixed width that the table does not give. Source-required forms include:

```text
Variable
2 or 16
0 to <n>
0–<n>
0 or n*2
0 or n*1
1 to 19
2 to 12
2–512
3+n*
Count * 4
Count * 3
```

`Variable` (capital V) is used when the source table’s Size cell is Variable (Bond Management Feature; truncated to the octets needed for the highest set feature bit). `2 or 16` is `gatt_uuid`. `0 to <n>` and similar spans are control-point or filter operands whose maximum the source states. `3+n*` is a feature field with a fixed leading octet count plus Feature Extension octets. `0 or n*2` is a homogeneous `uint16` array whose count is the remaining length (`heart_rate_measurement` RR-Interval). `Count * <octets>` is a Count-prefixed homogeneous array whose element width the source states (for example Health Sensor Features Codes). Bounded source cells such as `2 to 12` or `1 to 19` keep that spelling.

### Existing sizes

These spellings already appear in `bluetooth_sig/gss/`. Prefer the **size** Write forms above for a new table. Keep these only when copying a twin that already uses them, or when the source uses the same wording:

```text
"64"
variable
Variable
"variable"
0 or n*2
0 to 3
0 … 17
0–18
0–120
1 or 2
2 or 16
2–512
"0-18"
```

`new_alert` folds `variable` and `0–18` under one `size` key. `"variable"` is `udi_for_medical_devices`. `Variable` is `blood_pressure_record`. `"0-18"` is `record_access_control_point`. `0 … 17` is `cgm_specific_ops_control_point`. `0–120` is `object_name`. `1 or 2` is the alert-category masks. `2 or 16` is `object_type`.

## Field description lines

One line per fact, in this order when the fact exists: unit, scale, resolution, range, special value, remainder, presence.

### Write

Scaled integer, as `temperature`:

```text
Base Unit: org.bluetooth.unit.<quantity>.<unit>
Represented values: M = <M>, d = <d>, b = <b>
Unit is <unit> with a resolution of <step> <unit>.
Allowed range is: <low> to <high>.
A value of <hex> represents "<meaning>".
All other values are prohibited.
```

`M`, `d`, and `b` come from the source table. Put a space on each side of `=`. Use a straight double quote. `<hex>` is the raw sentinel (`0x8000`, `0xFFFF`, `0xFFFFFF`, `0xFFFFFFFF`), taken from the source table.

A medfloat field states the real-number range in words and the NRes and NaN sentences from `ammonia_concentration`:

```text
Allowed values are 0 and all positive real numbers.
The special value NRes is used to report a value outside the available range and resolution, possibly resulting from an overflow or underflow situation.
The special value NaN is used to report an invalid result from a computation step or to indicate missing data due to the hardware’s inability to provide a valid measurement, perhaps from sensor perturbation.
```

`battery_energy_status` also uses `Allowed values are all real numbers.` and `Allowed values are all positive real numbers.`

Presence, when bit `<n>` means this field is included:

```text
Present if bit <n> of Flags field is set to 1
```

Use `set to 0` when the flag’s `0 =` line is the case that selects this field (mmHg against kPa, Celsius against Fahrenheit, `uint8` against `uint16`, More Data). See Exceptions.

When a parameter is present only for named opcodes and the source has no Flags field, state the opcodes. Do not invent a Flags bit:

```text
Present if Op Code is <value>
Present if Op Code is <value> or <value>
```

A field whose values are in `fields`:

```text
See \autoref{sec:<identifier>/field/<slug>}.
```

`<slug>` is the field name in lower case, with spaces turned into underscores. Keep a hyphen that is part of the name (`type-sample_location`, `rr-interval`, `e2e-crc`).

A field that is another characteristic:

```text
Refer to the <Name> characteristic in \autoref{sec:<identifier>}
```

An external document is `\RefRef{iso_8601}`, `\RefRef{assigned_numbers}`, `\RefRef{ieee_11073_20601}`, or `\RefRef{gs1}`.

A UTF-8 string field:

```text
UTF-8 string
```

State the maximum in the characteristic description, as `fixed_string_16`:

```text
The Fixed String 16 characteristic is used to represent a variable-length UTF-8 string with a maximum length of 16 octets, see Volume 1, Part E, Section 2.9.3 in [1].
```

Codes written in the structure description, with no `fields` entry (`day_of_week`, `alert_level`):

```text
0: Unknown
1: Monday
8–255: Reserved for Future Use
```

```text
0x00: No Alert
0x01: Mild Alert
0x03–0xFF: Reserved for Future Use
```

### Existing files

Unit label:

```text
Base Unit:
org.bluetooth.unit.<quantity>.<unit>
Base unit: org.bluetooth.unit.<quantity>.<unit>
Unit: org.bluetooth.unit.<quantity>.<unit>
unit: org.bluetooth.unit.<quantity>.<unit>
Unit; org.bluetooth.unit.<quantity>.<unit>
Base Unit: org.bluetooth.unit.pressure.pascal;
```

The split lines are `acceleration`. Lower-case `Base unit:` is the battery characteristics. Lower-case `unit:` is `glucose_measurement`. `Unit;` is `date_of_threshold_assessment`. The semicolon after `pascal` is `blood_pressure_measurement`.

Scale spacing and an unlabelled scale:

```text
Represented values: M = 1, d = - 7, b = 0
Represented values: M = 1, d = 0, b =0
M = 1, d = 3, and b = 0
```

`d = - 7` is `length`. `b =0` is `co2_concentration`. The unlabelled line is the kilopascal fields of `blood_pressure_measurement`.

Resolution sentences follow the source table. Attested lines include `Unit is 1/100 of a kilometer per hour`, `Unit is 1/1024th of a second`, `Unit is 1/1024 second`, `Unit is 0.01 meter.`, and `The factor has a fixed-point representation, where the actual factor is (attribute value * 0.1).` Copy the twin file’s sentence.

Range label:

```text
Allowed range is <low> to <high>.
Minimum: <low>
Maximum: <high>
Minimum value: <low>
Maximum value: <high>
Minimum is <low>
Maximum <high>
Valid range <low> to <high>.
Valid range from <low> to <high>
The range is <low>–<high>.
```

`Minimum is` with `Maximum` and no colon is `light_output`. `date_time` puts range, unknown, and reserved in one description: `Year as defined by the Gregorian calendar. Valid range 1582 to 9999. A value of 0 means that the year is not known. All other values are Reserved for Future Use.`

Special-value spelling. Use the **Write** sentence in a new file.

```text
A value of 0x7E represents 'out of range'.
A value of 0x8000 represents ‘value is not known’.
A value of 127 represents ”value is not known”.
A value of 0xFFFFFF represents: Unknown
A raw value of 0x7F represents: Greater than 126.
A value of -128 means that the time zone offset is not known.
A value of 254 means drift is larger than 31.625s.
In addition to the above range, a special value is defined: 0 = Year is not known
```

Remainder spelling:

```text
All other values are Prohibited.
All other values are prohibited
All other values are reserved for future use.
All other values are Reserved for Future Use.
All other values: Reserved for Future Use
All other values = Reserved for Future Use
```

Lower case `reserved for future use` is `battery_level` and `tx_power_level`. The colon form is `dst_offset` and `ringer_control_point`. `All other values =` is `body_composition_feature`.

Other presence lines:

```text
Present if bit <n> of the Flags field is set to 1
Present if bit <n> of Presence Flags field is set to 1
Present if bits <n> and <m> of Flags field are set to 1
Present if value of Field Selector field is <n>
Present if E2E-CRC Supported bit in CGM Feature characteristic is set to 1
Present if Op Code is <value>
The presence of this field is defined by the service using this characteristic.
For the Read, Start, and Abort operations, this field is optional.
```

`glucose_measurement` selects the unit inside the description:

```text
If bit 2 of Flags field is set to 0,
unit: org.bluetooth.unit.mass_density.kilogram_per_liter
```

Other cross-references:

```text
See \autoref{sec:<identifier>/field/<slug>}
Refer to <Name> characteristic in \autoref{sec:<identifier>}
Refer to <Name> characteristic in \autoref{sec:<identifier>}.
Structure of the field matches the <Name> characteristic in \autoref{sec:<identifier>}.
The format of this field is the same as the format of the <Name> characteristic in \autoref{sec:<identifier>}.
```

`udi_for_medical_devices` string fields end with `Zero-terminated.`

## fields

### Write

Enumeration:

```yaml
- name: <Field name>
  description: The values of this field are defined below.
  values:
    - value: "0"
      description: <label>
    - value: 2–255
      description: Reserved for Future Use
```

`name` matches the structure `field`. Quote a single code. Leave an en-dash span unquoted.

Flag octet:

```yaml
- name: Flags
  description: The bits of this field are defined below.
  values:
    - bit: "0"
      description: |-
        <Name>
        0 = <meaning when clear>
        1 = <meaning when set>
    - bit: 5–7
      description: Reserved for Future Use
```

Quote one bit index. Leave a span unquoted, with an en dash.

A code cell may be the label only when the source table has no `0 =` / `1 =` lines (`Average Speed present`). A multi-bit cell uses `0b00 =` through `0b11 =` when the source table does.

### Existing files

Introductions also include `The values of this field are defined below` with no full stop, `The values of these fields are defined below.`, `The values of this field are defined in the following table.`, `These flags define which data fields are present in the characteristic value.`, and `The Flags field contains the flags as defined below.`

Spare-row text also includes `Prohibited`, `Defined by Service Specification`, `Defined by the service specification`, `Unknown User`, `Other`, and `Other / Unknown`. `Reserved For Future Use` is a `definition` on response-code rows of `cgm_specific_ops_control_point`, `cycling_power_control_point`, and `sc_control_point`. Battery files use `RFU`.

A hyphenated span is quoted: `"2-255"`, `"8-255"`.

`time_source` stores the short name in `definition` and the explanation in `description`. Its spare row is `value: "8-255"`, `definition: Reserved for Future Use`, `description: "-"`.

### Packed field

Two values in one octet, as `glucose_measurement` Type-Sample Location. The structure field is `struct`. The `fields` entry:

```yaml
- name: <Field name>
  description: The structure of this field is defined below.
  size_in_bits: true
  values:
    - field: <Part>
      data_type: uint4
      size: "4"
      description: See \autoref{sec:<identifier>/subfield/<slug>}
  subfields:
    - name: <Part>
      description: The values of this field are defined below.
      values:
        - value: "0x1"
          description: <label>
```

`contact_status_8` and `pushbutton_status_8` set `size_in_bits: true` on `characteristic` and use `uint1` or `uint2` structure fields. Several fields share one `fields` entry. Copy those files for another bit-packed status whose bit widths the source names (`uint1`, `uint2`, `uint3`, …). Uncertainty (Indoor Positioning Service 1.0, Table 3.4) is one octet with `uint1` / `uint3` / `uint3` / RFU bit fields under `size_in_bits: true`.

### Control point

Copy the control point whose columns match the source table.

`record_access_control_point` rows use `op_code_value`, `definition`, `operator`, `operand`, and `description`, plus `table_caption`.

`cycling_power_control_point` uses `parameter` and `parameter_type` in place of `operator` and `operand`, plus `section_title`.

`cgm_specific_ops_control_point` uses `operand` and `operand_data_type`, plus `section_title`.

Cell text from those tables: `N/A`, `Null`, `Not included`, `Defined per service`, `Value from Operator table`.

`recipe_control` and `heart_rate_control_point` are one `uint8` and `The values of this field are defined below.`

When no twin’s column keys match, write the structure fields the source procedure tables name (Op Code, Change_Counter, Volume_Setting, Parameter, Operand, …), with types and sizes from those tables, and put the opcode list in `fields` using the source column labels as keys (`op_code_value`, `opcode`, `requirement`, `operand`, or the source’s own names). Do not map the table onto `operator`/`operand` keys that the source does not use. The opcode selects a parameter layout; keep the parameter types from that layout and use the presence lines under Field description lines.

When expanding a Parameter into opcode-specific fields, keep the enclosing Parameter's size bound in the characteristic description. State all conditions for a response field, including the request opcode and result code when applicable. Keep procedure-support footnotes with the opcode table: for example, OACP's `C.1` defines when the server may support Abort (Object Transfer Service 1.0, Table 3.9).

Flag an opaque or external layout when the service gives no closed field table. If the service specifies a default layout and explicitly permits a higher-level specification to add a parameter, describe both cases. For OACP Execute the default has no request or response parameter; retain the enclosing tables' variable data type and leave the higher-level contents unspecified (Tables 3.8–3.10).

## Exceptions

An Exception records a source spelling or a layout rule that needs more detail than the basic Write form. Reuse an Exception when the source defines the same wire rule. Keep width, framing, presence and layout selection separate from a field's encoding.

### `system_id`

```yaml
- field: EUI-64
  type: uint64
  size: "64"
```

Keep `size: "64"` as the legacy bit count in this entry; the `uint64` occupies eight octets. Device Information Service 1.2, Section 3.7, defines the contents as an OUI followed by a manufacturer-defined identifier.

### `object_type` and `gatt_uuid`

```yaml
- field: Object Type
  type: gatt_uuid
  size: 2 or 16
```

Object Transfer Service 1.0, Section 3.2.3.1: the value is a 16-bit UUID (2 octets) or a 128-bit UUID (16 octets), and the client tells them apart by the length. Table 3.9 Note 1 calls that format `gatt_uuid`. The YAML description says `gatt_uuid` is not a Core data type. The same type and size apply to a trailing Characteristic UUID field (Environmental Sensing Service 1.0.1, Table 3.14 Descriptor Value Changed). See **type** Write for `gatt_uuid`.

### Signed magnitude

```yaml
- field: Latitude
  type: signed_magnitude32
  size: "4"
  description: |-
    Signed integer of size 32 bits encoded as signed magnitude.
    …
```

Indoor Positioning Service 1.0, Sections 3.2 and 3.3 (Latitude and Longitude), uses a 32-bit integer with sign-magnitude encoding. Keep `signed_magnitude32` as the YAML spelling for that encoding. For example, the integer −1 has the raw value `0x80000001`; `sint32` would instead give `0xFFFFFFFF` because it uses two's complement.

State the encoding, the coordinate mapping formula, the allowed numeric range and the raw `0x80000000` “not configured” sentinel in the description. That raw pattern has its own meaning and must stay distinct from numeric zero.

### Variable-length feature bitfields

```yaml
- field: Bond Management Feature
  type: boolean[<bit count of full table>]
  size: Variable
  description: |-
    …
```

Write every named bit and RFU range from the source table. Use `boolean[n]` for the defined bit allocation and keep the source size spelling. State the length rule separately:

- **Bond Management Feature** (Bond Management Service 1.0.1, Section 3.2 / Table 3.4): use `size: Variable`. The server sends only the octets needed to include the highest set feature bit.
- **Client Supported Features** (Core Specification 6.3, Volume 3, Part G, Section 7.2): omission of trailing all-zero octets is recommended. The server treats missing octets from the bit-allocation table as zero.
- **RC Feature** (Reconnection Configuration Service 1.0.1, Section 3.1 / Tables 3.2–3.3): use `boolean[24]` for the base bitfield defined in Table 3.3 and `size: 3+n*` from Table 3.2. Bit 23 indicates whether an extension octet follows; the most significant bit of each extension octet indicates whether another follows.

### `blood_pressure_record`

```yaml
- field: Recorded Characteristic
  type: Determined by UUID
  size: Variable
```

Blood Pressure Service 1.1.1, Section 3.7: the UUID selects the layout of the complete recorded characteristic value. A single notification can carry only a segment of that value. Keep the source's segment header, sequence number, UUID and optional E2E-CRC rules in the description; interpret the selected layout only once the characteristic value is complete.

### Homogeneous integer array

Copy the GSS twin whose element type and bound spelling match the source. Fixed counts, count bounds and counts taken from another field or from the remaining length are framing rules for the same array form.

#### `preferred_units`

```yaml
- field: Units
  type: uint16 [1-256]
  size: 2–512
```

The field is an array of 16-bit unit UUIDs. One to 256 UUIDs is 2 to 512 octets. Use this form when the whole characteristic (or field) is a homogeneous integer array and the source states the element count bounds.

#### `heart_rate_measurement` RR-Interval

```yaml
- field: RR-interval
  type: uint16[n]
  size: 0 or n*2
```

Heart Rate Service 1.0, Section 3.1.1.4: more than one RR-Interval can be present. For a 23-octet ATT_MTU a `uint8` heart-rate value allows 9 intervals without Energy Expended and 8 with it; a `uint16` heart-rate value allows 8 and 7. The value rows are `RR-Interval Value 0` (oldest), `\textellipsis`, and `RR-Interval Value n` (newest). Use `uint16[n]` and `0 or n*2` when the element count is the remaining characteristic length after fixed and optional fields.

#### `cycling_power_vector`

```yaml
- field: Instantaneous Force Magnitude Array
  type: sint16 [0–9]
  size: 0–18
```

Cycling Power Service 1.1.1, Section 3.5.1.4: for a 23-octet ATT_MTU the array holds at most 9 `sint16` values (18 octets) when the other optional fields are absent, and 6, 7, or 8 when they are present. The torque array uses the same bounds (Section 3.5.1.5). A server has one of the two arrays. Use `sint16 [0–9]` and `0–18` (or the source’s own bound) for a signed homogeneous array with a stated maximum element count.

#### Count-prefixed homogeneous array

Write the count as its own structure field, then write the array with the source type and size spellings. In the array description, name the exact field supplying the count. Health Sensor Features (Generic Health Sensor Service, Tables 3.4 and 3.6) uses Supported Observation Types Count for `uint32[Count]` codes (`Count * 4`) and Supported Device Specializations Count for `struct` tuples (`Count * 3`). Keep any flag-based presence condition separate from the element count.

### Repeated element sequence (`cgm_measurement`)

When the source value is one or more concatenated records or structures and the service defines the **element** layout completely, copy `cgm_measurement`:

```yaml
structure:
  - field: <Element name>(s)
    type: struct
    size: variable
    description: |-
      A sequence of one or more <Element name>s, concatenated as defined by the service.
      The structure of a <Element name> is defined in \autoref{sec:<identifier>/field/<slug>}.
fields:
  - name: <Element name>
    description: The structure of a <Element name> is defined below.
    values:
      - field: <Part>
        data_type: <type>
        size: "<octets>"
        description: …
```

In CGM Measurement (Continuous Glucose Monitoring Service, Section 3.1.1.1), each record begins with a Size field that includes itself and determines where that record ends. Use the same sequence pattern for fixed-width and length-prefixed elements with a complete element layout. Write the element once and state how its boundary is determined, how it repeats and what bounds the source gives (such as `struct[1-6]` / `2 to 12`).

When the source lists the element’s fields as the characteristic structure and states that that field sequence repeats (no separate “records” wrapper), list those fields once in `structure` with each field’s type and size, and put the repetition sentence on the first field’s description: `The sequence of fields from <First> through <Last> is repeated for each <element> in the array.` Use a preceding count field when the source has one (for example Num Groups), and state that the following field sequence is repeated that many times.

### `glucose_measurement` Time Offset

```yaml
type: int16
```

Glucose Service 1.0.1, Section 3.1.1.4, defines a 16-bit signed integer. Keep `int16` here as a legacy alias for `sint16`. Use `sint16` for a new 16-bit two's-complement field (Core Specification 6.3, Volume 1, Part E, Section 2.9.1).

### `coefficient`

```yaml
type: float32
size: "4"
description: Unit is unitless.
```

Section 2.9.1 defines `float32` as IEEE 754. Use it only when the source table specifies that type.

### `intermediate_cuff_pressure`

The Diastolic and Mean Arterial Pressure fields are unused because this characteristic copies the Blood Pressure Measurement layout and uses only the current cuff pressure. Keep their type and `size: "2"` and record the required NaN value:

```text
This subfield is not used and is set to the special value NaN.
```

### Read and write layouts

Use this when the defining service value section gives separate, complete read and write tables. Preserve each operation's field order, names, types, sizes and presence conditions, including any differences between operations. If statements for the same operation disagree, flag the conflict rather than treating them as separate layouts.

`structures` replaces `structure`. `read` is the read table. `write` is the write table. When the source uses the read table for notifications, `read` is that table; say so in the description. Do not add a third copy of the fields.

```yaml
structures:
  read:
    - field: <Field name>
      type: <type>
      size: "<octets>"
      description: |-
        <line>
  write:
    - field: <Field name>
      type: <type>
      size: "<octets>"
      description: |-
        <line>
```

Field keys stay in the Write order. Optional fields, value tables, and bit tables use the same spellings as a single `structure`. The description uses one structure sentence per table, in source order, with the source’s operation words:

```text
The structure of this characteristic when read is defined below.
The structure of this characteristic when written is defined below.
```

When the source heading is “when read or notified”, use that phrase instead of “when read”.

Industrial Measurement Device Service 1.0, Section 3.6 (Work Cycle Data): Table 3.21 is the read and notify value; Table 3.22 is the write value. Section 3.7 (Service Cycle Data): Next Service Date, Max Use Time and Max Work Cycles Count are flag-gated on read (Tables 3.26–3.27) and mandatory on write (Table 3.25).

### Octet sequence

Use this when the defining section describes the value as an octet sequence, or states an octet-length limit, and does not name inner fields. Write one structure field of type `uint8[n]`, an array of octets. When the source states a maximum length and no minimum, use `size: 0–<maximum>`; when it leaves the length unspecified, use `size: variable`. Do not add fields from a document outside that section.

HID Service Specification 1.1, Sections 2.6.1 and 2.6.2 (Report Map): the value holds the formatting information for Input, Output, and Feature Report data, and its length is limited to 512 octets. `size` is `0–512`. Zephyr `read_report_map` (`subsys/bluetooth/services/hids/hids.c`) and BlueZ `report_map_read_cb` (`src/shared/hog.c`) return those octets unchanged.

Section 2.5.2 (Report): the value contains Input Report, Output Report, or Feature Report data. The section states no length. `size` is `variable`. Zephyr `read_report` and `write_report` copy the buffer. BlueZ `report_value_cb` passes the notification bytes to `bt_uhid_input`.

Sections 2.7.2, 2.8.2, and 2.9.2 call the boot report values an array of octets whose meaning is the USB HID boot report. That layout is USB HID 1.11 Appendix B, not this Exception. Write those fields. Do not name a wheel: Appendix B calls mouse bytes after the third device-specific.

### More Data

`treadmill_data`, `rower_data`, `indoor_bike_data`, `cross_trainer_data`, `stair_climber_data`, and `step_climber_data` name bit 0 `More Data`. Keep the leading field types and mark their presence with `Present if bit 0 of Flags field is set to 0`.

Fitness Machine Service 1.0.1, Section 4.19: More Data is 0, and those fields are included, on a notification that finishes the Data Record. A split record uses 1 until that last notification.

### Do not reproduce

These lines are confined to the named file. A new file uses the **Write** form.

```text
The structure of this characteristic is defined below
A value of 0xFFFFFE: represents: Greater than 0xFFFFFD
Unit: org.bluetooth.unit. electrical_apparent_energy.kilovolt_ampere_hour
Unit: org.bluetooth.unit.thermodynamic_temperature.degree_celsius.
Base Unit: org.bluetooth.unit.plane_angle.degree. Minimum value: 0 Maximum value: 359.99
```

`event_statistics` has no full stop. The colon after `0xFFFFFE` is one field of `battery_time_status`; the other two time fields in that file have no colon there. The space after `unit.` is `apparent_energy_32` and `apparent_power`. The full stop after the unit identifier is `temperature_measurement` and `intermediate_temperature`. The single-line range is `magnetic_declination`.
