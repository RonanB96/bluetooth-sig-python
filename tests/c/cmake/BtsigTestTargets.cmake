include_guard(GLOBAL)

set_property(GLOBAL PROPERTY BTSIG_TEST_RUNTIME_SOURCES "")
set_property(GLOBAL PROPERTY BTSIG_TEST_UNIT_TARGETS "")
set(BTSIG_TEST_MANIFEST_SCRIPT "${CMAKE_CURRENT_LIST_DIR}/CheckSourceManifest.cmake")

function(btsig_configure_test_target target label)
    target_compile_features(${target} PRIVATE c_std_11)
    set_target_properties(${target} PROPERTIES C_EXTENSIONS OFF)
    target_link_libraries(${target} PRIVATE cmocka::cmocka btsig::warnings)
    target_link_libraries(${target} PRIVATE btsig_test_support)
    if(NOT WIN32)
        target_link_libraries(${target} PRIVATE m)
    endif()
    if(BTSIG_TEST_SANITIZERS)
        target_compile_options(${target} PRIVATE
            "$<$<C_COMPILER_ID:GNU,Clang,AppleClang>:-fsanitize=address,undefined;-fno-omit-frame-pointer>")
        target_link_options(${target} PRIVATE
            "$<$<C_COMPILER_ID:GNU,Clang,AppleClang>:-fsanitize=address,undefined>")
    endif()
    if(BTSIG_TEST_COVERAGE)
        target_compile_options(${target} PRIVATE "$<$<C_COMPILER_ID:GNU,Clang>:--coverage>")
        target_link_options(${target} PRIVATE "$<$<C_COMPILER_ID:GNU,Clang>:--coverage>")
    endif()
    add_test(NAME ${target} COMMAND ${target})
    set_tests_properties(${target} PROPERTIES LABELS "${label}")
endfunction()

# Header-only modules have no handwritten .c, so they are outside the source manifest.
function(btsig_add_header_unit_test target test_source)
    add_executable(${target} ${test_source})
    target_include_directories(${target} PRIVATE "${BTSIG_SOURCE_ROOT}/types/include")
    btsig_configure_test_target(${target} unit)
endfunction()

function(btsig_add_unit_test target production_source test_source)
    add_executable(${target} ${production_source} ${test_source} ${ARGN})
    target_include_directories(${target} PRIVATE
        "${BTSIG_SOURCE_ROOT}/codec/include"
        "${BTSIG_SOURCE_ROOT}/codec/src"
        "${BTSIG_SOURCE_ROOT}/schema/include"
        "${BTSIG_SOURCE_ROOT}/types/include"
        "${BTSIG_SOURCE_ROOT}/wire/include"
        "${BTSIG_SOURCE_ROOT}/wire/src"
        "${CMAKE_CURRENT_SOURCE_DIR}/support")
    btsig_configure_test_target(${target} unit)
    set_property(GLOBAL APPEND PROPERTY BTSIG_TEST_RUNTIME_SOURCES "${production_source}")
    set_property(GLOBAL APPEND PROPERTY BTSIG_TEST_UNIT_TARGETS "${target}")
endfunction()

function(btsig_add_component_test target label)
    add_executable(${target} ${ARGN})
    target_include_directories(${target} PRIVATE
        "${BTSIG_SOURCE_ROOT}/codec/include"
        "${BTSIG_SOURCE_ROOT}/codec/src"
        "${BTSIG_SOURCE_ROOT}/schema/include"
        "${BTSIG_SOURCE_ROOT}/types/include"
        "${BTSIG_SOURCE_ROOT}/wire/include"
        "${BTSIG_SOURCE_ROOT}/wire/src"
        "${CMAKE_CURRENT_SOURCE_DIR}/../support")
    btsig_configure_test_target(${target} ${label})
endfunction()

function(btsig_add_system_test target test_source)
    add_executable(${target} ${test_source} ${ARGN})
    target_link_libraries(${target} PRIVATE btsig::btsig)
    btsig_configure_test_target(${target} system)
endfunction()

function(btsig_add_source_manifest_target)
    file(GLOB_RECURSE runtime_sources
        CONFIGURE_DEPENDS
        "${BTSIG_SOURCE_ROOT}/codec/src/*.c"
        "${BTSIG_SOURCE_ROOT}/schema/src/*.c"
        "${BTSIG_SOURCE_ROOT}/types/src/*.c"
        "${BTSIG_SOURCE_ROOT}/wire/src/*.c")
    list(SORT runtime_sources)
    get_property(tested_sources GLOBAL PROPERTY BTSIG_TEST_RUNTIME_SOURCES)
    list(SORT tested_sources)
    add_custom_target(btsig_c_source_test_manifest
        COMMAND "${CMAKE_COMMAND}"
            "-DRUNTIME_SOURCES=${runtime_sources}"
            "-DTESTED_SOURCES=${tested_sources}"
            -P "${BTSIG_TEST_MANIFEST_SCRIPT}"
        VERBATIM)
endfunction()
