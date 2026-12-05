set(WIRE_SRC "${BTSIG_SOURCE_ROOT}/wire/src")

btsig_add_unit_test(btsig_wire_bitfield_unit "${WIRE_SRC}/bitfield.c" bitfield_test.c)
btsig_add_unit_test(btsig_wire_decimal_unit "${WIRE_SRC}/decimal.c" decimal_test.c)
btsig_add_unit_test(btsig_wire_ieee754_unit "${WIRE_SRC}/ieee754.c" ieee754_test.c)
btsig_add_unit_test(btsig_wire_medfloat_unit "${WIRE_SRC}/medfloat.c" medfloat_test.c "${WIRE_SRC}/decimal.c")
btsig_add_unit_test(
    btsig_wire_medfloat_decode_unit "${WIRE_SRC}/medfloat_decode.c" medfloat_decode_test.c
    "${WIRE_SRC}/bitfield.c" "${WIRE_SRC}/decimal.c" "${WIRE_SRC}/medfloat.c")
btsig_add_unit_test(
    btsig_wire_medfloat_encode_unit "${WIRE_SRC}/medfloat_encode.c" medfloat_encode_test.c
    "${WIRE_SRC}/bitfield.c" "${WIRE_SRC}/decimal.c" "${WIRE_SRC}/medfloat.c")
btsig_add_unit_test(
    btsig_wire_real_unit "${WIRE_SRC}/real.c" real_test.c
    "${WIRE_SRC}/bitfield.c" "${WIRE_SRC}/decimal.c" "${WIRE_SRC}/ieee754.c"
    "${WIRE_SRC}/medfloat.c" "${WIRE_SRC}/medfloat_decode.c" "${WIRE_SRC}/medfloat_encode.c")
btsig_add_unit_test(btsig_wire_subbyte_unit "${WIRE_SRC}/subbyte.c" subbyte_test.c)
btsig_add_unit_test(btsig_wire_word_unit "${WIRE_SRC}/word.c" word_test.c "${WIRE_SRC}/bitfield.c")
