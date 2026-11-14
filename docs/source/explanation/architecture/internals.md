# Internal Architecture

## Layout

```text
btsig/modules/{types,schema,wire,codec}
btsig/generated/<name>     emitted codec
btsig/override/<name>      replaces generated/<name>
tools/gss_ir               YAML → IR → C
generated/errors.json      normaliser failures
```

`btsig/modules/CMakeLists.txt` builds `btsig::characteristics` from `generated/*/src/*.c`, skipping a name that exists under `override/`.

## Call

`btsig_decode_<name>` / `btsig_encode_<name>` call `btsig_codec_decode` / `btsig_codec_encode` with the descriptor and `sizeof` the struct. Failure returns `btsig_error`.

Member types: ADR-013. `codec.c` copies UTF-8 octets and does not reject an invalid sequence (`.tmp/plan.md` story B).

Generated units `_Static_assert` schema version, struct size, member offsets, and enum width.

Overrides: `device_name`, `protocol_mode`, `service_changed`, `volume_state`.

## Regenerate

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
```

`tools/gss_ir/characteristics.json` is the blacklist. Empty means attempt every characteristic. Only `tools/gss_ir/sources/` reads YAML.

Sample: `examples/characteristic_api/` links `btsig::characteristics`.
