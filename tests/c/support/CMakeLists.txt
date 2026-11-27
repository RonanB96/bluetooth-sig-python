add_library(btsig_test_support test_support.c codec_fakes.c)
target_include_directories(btsig_test_support PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_include_directories(btsig_test_support PRIVATE
"${BTSIG_SOURCE_ROOT}/codec/include"
    "${BTSIG_SOURCE_ROOT}/codec/src"
    "${BTSIG_SOURCE_ROOT}/schema/include"
"${BTSIG_SOURCE_ROOT}/types/include"
"${BTSIG_SOURCE_ROOT}/wire/include")
target_compile_features(btsig_test_support PRIVATE c_std_11)
set_target_properties(btsig_test_support PROPERTIES C_EXTENSIONS OFF)
target_link_libraries(btsig_test_support PUBLIC cmocka::cmocka PRIVATE btsig::warnings)
