# What the library solves

Bluetooth SIG schemas describe wire layouts, units, scaling, sentinels, enumerations and conditional
fields. Reimplementing those transformations in each application creates duplicated interpretation
and status handling.

The library moves that work into build-time generation and one C11 runtime:

```text
SIG YAML and supplementary documents
            |
            v
canonical schema IR
            |
            v
typed C values + descriptors + decode/encode functions
```

For a known generated characteristic, callers provide value octets and receive the schema value
used by the generated API. Encode performs the reverse operation and validates representable values.
Advertising Data uses the same descriptor-driven codec after LTV framing has been separated from
the payload.

The library deliberately stops at schema interpretation:

- a BLE stack supplies bytes and handles discovery and transport;
- generated C values are owned by the application;
- profiles and connection state are outside the current runtime.
- service membership is a generated table lookup. The codec does not hardcode a service.

This boundary allows the same codec to be linked into host and embedded C/C++ consumers without
putting a transport backend below `btsig/`.
