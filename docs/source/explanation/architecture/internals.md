# Internal Architecture

## Layout

```text
btsig/modules/{types,schema,wire,codec}
btsig/generated/<name>     emitted codec
tools/gss_ir               YAML → IR → C
generated/errors.json      normaliser failures
```

`btsig/CMakeLists.txt` defines `btsig::btsig`. Each subdirectory adds its sources.

The codec's `decode.c` and `encode.c` own scalar conversion and field traversal; `tail.c` owns UTF-8 and UUID tail copying. The wire module's `bitfield.h` provides the shared mask, extract, sign-extend and two's complement helpers that the codec, `word.c` and the medical-float units use. `medfloat.c` owns the medical-float formats and decimal arithmetic, with conversion in `medfloat_decode.c` and `medfloat_encode.c`.

Schema `field.h` defines resolved field types, `concern.h` defines stored rows and concern-data encoding, and `descriptor.h` defines characteristic tables, identity and layout. Including `descriptor.h` provides all three.

Build-time `emit_cpp.py` owns file I/O and the command entry point. Units under `tools/gss_ir/emission/` own naming, member layout, enumeration rendering, public headers and descriptor translation units.

Normalisation `assemble.py` owns document assembly and recursive structure resolution. `field_builders.py` constructs scalar fields, `value_tables.py` resolves table references, and `source_paths.py` locates inputs. `named_values.py` dispatches ordinary tables to `code_values.py` and packed groups to `packed_values.py`; both reuse `value_names.py`, while `packed_lines.py` recognises group lines.

## Call

`btsig_decode_<name>` / `btsig_encode_<name>` call `btsig_codec_decode` / `btsig_codec_encode` with the descriptor and `sizeof` the struct. Failure returns `btsig_error`.

Member types: ADR-013. `tail.c` copies UTF-8 octets and does not reject an invalid sequence (`.tmp/plan.md` story B).

Generated units `_Static_assert` schema version, struct size, member offsets, and enum width.

Supplement documents in `tools/gss_ir/gss_supplement/` (`gap.device_name`, `protocol_mode`, `gatt.service_changed`, `volume_state`) cover characteristics the SIG GSS repository lacks; each cites its specification section.

## Regenerate

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
```

`tools/gss_ir/characteristics.json` is the blacklist. Empty means attempt every characteristic. Only `tools/gss_ir/sources/` reads YAML.

Sample: `examples/characteristic_api/` links `btsig::btsig`.
