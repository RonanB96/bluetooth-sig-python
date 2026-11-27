target_sources(btsig PRIVATE
    src/codec.c
    src/error.c
    src/bits.c
    src/layout.c
    src/scale.c
    src/check.c
    src/member.c
    src/field.c
    src/tail.c
    src/array.c
    src/decode.c
    src/encode.c)
target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")
