# API model

The public API is split by purpose:

- generated characteristic functions provide the type-checked boundary for one selected schema;
- the descriptor codec exposes the common implementation to generic tooling;
- Advertising Data functions separate LTV framing, payload translation and construction;
- assigned-number functions resolve display names;
- the membership helper checks a service UUID and characteristic UUID against generated tables;
- characteristic UUID dispatch returns the generated codec for an assigned 16-bit UUID or SIG-base
  128-bit expansion.

The exact headers, function names and status values are in the
[C API reference](../api/index.md). Task-oriented calls are documented in the
[characteristic](../how-to/characteristics.md) and
[Advertising Data](../how-to/advertising-parsing.md) guides.

## Typed values

A generated value contains the schema interpretation, not a second raw representation. Scaling,
sentinel handling, enumerations and nested storage therefore happen at the decode/encode boundary.
The caller owns that value and all caller-provided buffers.

## Descriptor use

Generated wrappers are a convenience and type boundary over the descriptor codec. Generic
infrastructure can call the descriptor API directly, but it then becomes responsible for selecting
the matching descriptor and preserving the generated value's exact size.

## Advertising Data

Framing and payload translation are deliberately separate. The iterator handles LTV structure
boundaries; typed payload functions apply a generated schema to one value. Parsed entries may borrow
raw input spans and use caller-owned scratch for typed values.

## Names are not dispatch

Assigned-number lookup functions return names for recognised values. They do not select or invoke a
characteristic codec. Characteristic UUID dispatch looks up the generated descriptor table. Named
decode and encode functions remain.
