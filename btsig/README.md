# `btsig` C11 schema library

Maintainer note for the C11 library tree. This file explains ownership and build composition;
consumer entry points and signatures are documented in the C API reference.

## Layout

```text
modules/
  types/         status, UUID and text types
  schema/        compact descriptors and stored concerns
  wire/          integer, sub-byte, IEEE-754 and medical-float operations
  codec/         descriptor-driven characteristic decode and encode
  advertising/   LTV iterator, parsed advertisement and builder
generated/
  <name>/        generated characteristic codec
  ad/            generated AD payload codecs and registry
  assigned_numbers/ generated company, service and Appearance name lookup
  enumerations/  generated shared enumerations
  service_membership/ generated service UUID rows, membership tables and helper
  service_data/  generated Service Data remainder codecs and UUID lookup
  descriptors/   generated GATT descriptor codecs and UUID lookup
```

Generated files must not be hand-edited.

## Composition rules

- `btsig::btsig` is the primary consumer link target.
- `btsig::warnings` is an optional compiler-warning interface used by repository targets.
- Runtime code under `modules/` does not import Bluetooth stack headers.
- `generated/` is emitter output and must not be hand-edited.
- Handwritten C APIs and build configuration belong in `modules/`.
- Assigned-number name lookup and the service-membership helper are public APIs emitted into
  `generated/`; they are not handwritten wrappers.

See the [C API reference](../docs/source/api/index.md) for signatures, the
[build tutorial](../docs/source/tutorials/installation.md) for consumer setup, and the
[IR contract](../tools/gss_ir/README.md) for generation ownership.
