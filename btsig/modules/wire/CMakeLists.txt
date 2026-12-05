target_sources(btsig PRIVATE
    src/bitfield.c
    src/decimal.c
    src/word.c
    src/medfloat.c
    src/medfloat_decode.c
    src/medfloat_encode.c
    src/ieee754.c
    src/real.c
    src/subbyte.c)
target_include_directories(btsig
    PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>"
    PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src")
