# Architecture overview

## Product boundary

The runtime is a C11 static library. It receives already-framed characteristic or Advertising Data
payloads and returns typed schema values. BLE stack behaviour stays in the consuming application.

```text
bluetooth_sig/ read-only YAML
          |
          v
tools/gss_ir/sources -> normalisation -> canonical IR
          |
          v
tools/gss_ir/emission -> btsig/generated
          |
          v
btsig::btsig (types + schema + wire + codec + advertising + generated APIs)
```

## Runtime call path

```text
btsig_decode_<name>
    -> btsig_codec_decode
        -> row/layout traversal
        -> wire conversion
        -> range/sentinel/allowed checks

btsig_ad_parse_payload
    -> LTV iterator
    -> AD descriptor lookup
    -> btsig_codec_decode
```

Generated functions retain the typed public API. Named
`btsig_characteristic_descriptor_<name>()` accessors and
`btsig_characteristic_descriptor_by_uuid` return the same generated descriptor
that decode and encode use. Named GATT descriptor codecs and
`btsig_gatt_descriptor_by_uuid` use the same descriptor-driven codec. The
descriptor records member offsets, wire representation, concerns, presence and
repeat rules.

## Build targets

`btsig/CMakeLists.txt` defines:

- `btsig::btsig`, the link target;
- `btsig::warnings`, the shared compiler-warning interface.

The internal modules are source groups below one static library rather than separately published
targets.

For exact source ownership and failure classification, see
[Build-time source registries](registry-system.md).
