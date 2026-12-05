set(CODEC_SRC "${BTSIG_SOURCE_ROOT}/codec/src")
set(WIRE_SRC "${BTSIG_SOURCE_ROOT}/wire/src")
set(CODEC_RUNTIME
    "${CODEC_SRC}/array.c"
    "${CODEC_SRC}/bits.c"
    "${CODEC_SRC}/check.c"
    "${CODEC_SRC}/codec.c"
    "${CODEC_SRC}/decode.c"
    "${CODEC_SRC}/encode.c"
    "${CODEC_SRC}/error.c"
    "${CODEC_SRC}/field.c"
    "${CODEC_SRC}/layout.c"
    "${CODEC_SRC}/member.c"
    "${CODEC_SRC}/scale.c"
    "${CODEC_SRC}/tail.c")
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

btsig_add_component_test(btsig_wire_integration integration wire_integration_test.c ${WIRE_RUNTIME})
btsig_add_component_test(
    btsig_descriptor_integration integration descriptor_integration_test.c ${CODEC_RUNTIME} ${WIRE_RUNTIME})

set(GENERATED_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../../btsig/generated")
set(GENERATED_SOURCES
    "${GENERATED_ROOT}/body_composition_feature/src/body_composition_feature.c"
    "${GENERATED_ROOT}/media_player_name/src/media_player_name.c"
    "${GENERATED_ROOT}/object_type/src/object_type.c"
    "${GENERATED_ROOT}/report_map/src/report_map.c"
    "${GENERATED_ROOT}/rsc_measurement/src/rsc_measurement.c")
btsig_add_component_test(
    btsig_generated_codec_integration integration generated_codec_integration_test.c
    ${CODEC_RUNTIME} ${WIRE_RUNTIME} ${GENERATED_SOURCES})
foreach(characteristic IN ITEMS
    body_composition_feature media_player_name object_type report_map rsc_measurement)
    target_include_directories(
        btsig_generated_codec_integration PRIVATE "${GENERATED_ROOT}/${characteristic}/include")
endforeach()
target_include_directories(
    btsig_generated_codec_integration PRIVATE "${GENERATED_ROOT}/enumerations/include")
