# Architecture Overview

C11 characteristic codec in `btsig/`. A known characteristic or an assigned UUID plus bytes returns the schema value. Encode is the reverse. Decisions: [decisions.md](decisions.md).

```text
bluetooth_sig YAML → tools/gss_ir → btsig/generated
btsig/override/<name> replaces btsig/generated/<name>
btsig_decode_* / btsig_encode_* → btsig_codec_* → btsig_wire
```

Targets: `btsig::types`, `btsig::schema`, `btsig::wire`, `btsig::codec`, `btsig::characteristics`.
`btsig_wire` and `btsig_codec` link libm. Callers own the value buffer. The library does not open a connection.

Coverage and service YAML scope: ADR-015 and `.tmp/plan.md`.
