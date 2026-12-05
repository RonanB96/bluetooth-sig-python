cmake_minimum_required(VERSION 3.24)

project(btsig_c_tests LANGUAGES C)

option(BTSIG_TEST_SANITIZERS "Build C tests with address and undefined behaviour sanitisers" OFF)
option(BTSIG_TEST_COVERAGE "Build C tests with coverage instrumentation" OFF)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

enable_testing()

find_package(cmocka 1.1.5 CONFIG REQUIRED)
if(NOT TARGET cmocka::cmocka)
    add_library(cmocka_imported UNKNOWN IMPORTED)
    set_target_properties(cmocka_imported PROPERTIES
        IMPORTED_LOCATION "${CMOCKA_LIBRARIES}"
        INTERFACE_INCLUDE_DIRECTORIES "${CMOCKA_INCLUDE_DIR}")
    add_library(cmocka::cmocka ALIAS cmocka_imported)
endif()

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
include(BtsigTestTargets)

add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/../../btsig" "${CMAKE_CURRENT_BINARY_DIR}/btsig" EXCLUDE_FROM_ALL)

set(BTSIG_SOURCE_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../btsig/modules")
add_subdirectory(unit)
add_subdirectory(integration)
add_subdirectory(system)
add_subdirectory(support)

btsig_add_source_manifest_target()
