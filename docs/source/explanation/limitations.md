# Limitations

- No Classic Bluetooth transport, SDP, ATT, L2CAP, HCI, or adapter control.
- No GATT server role.
- No runtime YAML load. Change SIG data by regenerating and rebuilding.
- `btsig_wire` and `btsig_codec` link libm.
- Characteristic gaps are the rows in `generated/errors.json`.
- GATT service tables are not generated yet.

Not in this library: advertising PDU codec, profiles, or a connection API.
