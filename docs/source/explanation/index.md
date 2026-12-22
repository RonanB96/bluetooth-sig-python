# Understanding the library

These pages explain the supported C11 product and its design boundaries.

- [What it solves](what-it-solves.md) describes the schema-to-value contract.
- [API overview](api-overview.md) describes the callable C surfaces.
- [Limitations](limitations.md) names deliberately excluded and incomplete behaviour.
- [Architecture overview](architecture/overview.md) shows the source-to-C pipeline.
- [Architecture decisions](architecture/decisions.md) records accepted and proposed design decisions.
- [Codec conflicts](architecture/codec-conflicts.md) records source and API decisions that remain
  unresolved.

An assigned characteristic UUID is available to the generator and descriptors. Public lookup
returns the generated codec for that assigned 16-bit UUID or its SIG-base 128-bit form. Unknown
and non-SIG UUIDs return `BTSIG_UNKNOWN_UUID`. The membership helper checks whether a generated
table permits a characteristic UUID on a service UUID.

```{toctree}
:maxdepth: 1
:hidden:

what-it-solves
api-overview
limitations
architecture/overview
architecture/decisions
architecture/codec-conflicts
architecture/internals
architecture/registry-system
```
