# Integrate `btsig` with a BLE stack

The library is a value codec. It expects characteristic bytes and returns typed schema values. It
does not discover devices, open connections, read attributes or control a controller.

## 1. Keep transport outside `btsig`

Use the application's BLE stack for the following:

- advertising scan and report reassembly;
- service and characteristic discovery;
- read, write and notification I/O;
- security and connection lifecycle.

Pass only the received value octets into a generated characteristic API or the Advertising Data
parser.

## 2. Select the schema

Use a generated named API when the application already knows the characteristic. Use
`btsig_characteristic_descriptor_for_uuid` when the UUID arrives from discovery. Unknown and
non-SIG UUIDs return `BTSIG_UNKNOWN_UUID`.

```c
btsig_battery_level value = {0};
btsig_error error = btsig_decode_battery_level(
    (btsig_bytes){notification_data, notification_size},
    NULL,
    &value);
```

```c
const btsig_characteristic_descriptor *descriptor = NULL;
btsig_error error = btsig_characteristic_descriptor_for_uuid(&uuid, &descriptor);
if (error.status == BTSIG_OK) {
    error = btsig_codec_decode(
        descriptor,
        (btsig_bytes){notification_data, notification_size},
        NULL,
        &value,
        sizeof(value));
}
```

## 3. Preserve lifetime boundaries

- Input bytes may be reused after a decode returns; decoded UTF-8 and byte-array storage is inline
  in the generated value.
- Advertising parser entries borrow their raw spans from the original payload. Keep that payload
  stable while using `raw`.
- Parsed Advertising Data typed values use caller-provided aligned scratch storage.
- The caller owns encode output and all public values.

## 4. Handle every error status

Do not assume a decode from an external device succeeds. Handle truncation, trailing length, range
failure, malformed UTF-8 where schema validation applies, sentinels and unknown AD types according
to `btsig_error.status`.

## 5. Keep stack-specific code in an adapter

Examples and applications may adapt BlueZ, Zephyr, NimBLE, Windows or platform APIs around
`btsig`. Do not add those headers or dependencies below `btsig/`.
