# Why Use This Library?

The library decodes and encodes Bluetooth SIG characteristic values as typed C structs. Layouts come from GSS YAML through `tools/gss_ir` into `btsig/generated/`. `btsig/override/` replaces a generated codec of the same name.

It links into C and C++ firmware and host programs. It does not open a BLE connection.

Value rules: [ADR-013](architecture/decisions.md). Limits: [limitations](limitations.md).
