set(CODEC_SRC "${BTSIG_SOURCE_ROOT}/codec/src")
set(WIRE_SRC "${BTSIG_SOURCE_ROOT}/wire/src")
set(WIRE_RUNTIME
    "${WIRE_SRC}/bitfield.c"
    "${WIRE_SRC}/decimal.c"
    "${WIRE_SRC}/ieee754.c"
    "${WIRE_SRC}/medfloat.c"
    "${WIRE_SRC}/medfloat_decode.c"
    "${WIRE_SRC}/medfloat_encode.c"
    "${WIRE_SRC}/real.c"
    "${WIRE_SRC}/subbyte.c"
    "${WIRE_SRC}/word.c")
set(CODEC_HELPERS
    "${CODEC_SRC}/array.c"
    "${CODEC_SRC}/bits.c"
    "${CODEC_SRC}/check.c"
    "${CODEC_SRC}/error.c"
    "${CODEC_SRC}/field.c"
    "${CODEC_SRC}/layout.c"
    "${CODEC_SRC}/member.c"
    "${CODEC_SRC}/scale.c"
    "${CODEC_SRC}/tail.c")

btsig_add_unit_test(btsig_codec_error_unit "${CODEC_SRC}/error.c" error_test.c)
btsig_add_unit_test(btsig_codec_check_unit "${CODEC_SRC}/check.c" check_test.c "${CODEC_SRC}/error.c")
btsig_add_unit_test(btsig_codec_scale_unit "${CODEC_SRC}/scale.c" scale_test.c
                    "${CODEC_SRC}/error.c" "${WIRE_SRC}/decimal.c")
btsig_add_unit_test(btsig_codec_member_unit "${CODEC_SRC}/member.c" member_test.c
                    "${CODEC_SRC}/error.c" "${CODEC_SRC}/scale.c" "${WIRE_SRC}/decimal.c")
btsig_add_unit_test(btsig_codec_field_unit "${CODEC_SRC}/field.c" field_test.c
                    "${WIRE_SRC}/bitfield.c" "${WIRE_SRC}/subbyte.c" "${WIRE_SRC}/word.c")
btsig_add_unit_test(btsig_codec_bits_unit "${CODEC_SRC}/bits.c" bits_test.c
                    "${CODEC_SRC}/field.c" "${WIRE_SRC}/bitfield.c"
                    "${WIRE_SRC}/subbyte.c" "${WIRE_SRC}/word.c")
btsig_add_unit_test(btsig_codec_tail_unit "${CODEC_SRC}/tail.c" tail_test.c "${CODEC_SRC}/error.c")
btsig_add_unit_test(btsig_codec_array_unit "${CODEC_SRC}/array.c" array_test.c
                    "${CODEC_SRC}/check.c" "${CODEC_SRC}/error.c" "${CODEC_SRC}/member.c"
                    "${CODEC_SRC}/scale.c" "${CODEC_SRC}/tail.c"
                    "${WIRE_SRC}/bitfield.c" "${WIRE_SRC}/decimal.c" "${WIRE_SRC}/word.c")
btsig_add_unit_test(btsig_codec_layout_unit "${CODEC_SRC}/layout.c" layout_test.c
                    "${CODEC_SRC}/bits.c" "${CODEC_SRC}/error.c" "${CODEC_SRC}/field.c"
                    "${WIRE_SRC}/bitfield.c" "${WIRE_SRC}/subbyte.c" "${WIRE_SRC}/word.c")
btsig_add_unit_test(btsig_codec_decode_unit "${CODEC_SRC}/decode.c" decode_test.c
                    ${CODEC_HELPERS} ${WIRE_RUNTIME})
btsig_add_unit_test(btsig_codec_encode_unit "${CODEC_SRC}/encode.c" encode_test.c
                    ${CODEC_HELPERS} ${WIRE_RUNTIME})
btsig_add_unit_test(btsig_codec_codec_unit "${CODEC_SRC}/codec.c" codec_test.c
                    "${CODEC_SRC}/check.c" "${CODEC_SRC}/error.c")
