cmake_minimum_required(VERSION 3.24)

if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    set(CMAKE_C_STANDARD 11)
    set(CMAKE_C_STANDARD_REQUIRED ON)
    set(CMAKE_C_EXTENSIONS OFF)
    set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
    if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
        set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type")
    endif()
    project(btsig LANGUAGES C)
endif()

option(BTSIG_WERROR "Treat compiler warnings as errors in btsig" ON)

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
include(BtsigKconfig)
include(BtsigCharacteristics)

add_library(btsig_warnings INTERFACE)
add_library(btsig::warnings ALIAS btsig_warnings)
target_compile_options(btsig_warnings INTERFACE
    "$<$<C_COMPILER_ID:GNU,Clang,AppleClang>:-Wall;-Wextra;-Wpedantic;-Wshadow;-Wundef>"
    "$<$<C_COMPILER_ID:MSVC>:/W4>")
if(BTSIG_WERROR)
    target_compile_options(btsig_warnings INTERFACE
        "$<$<C_COMPILER_ID:GNU,Clang,AppleClang>:-Werror>"
        "$<$<C_COMPILER_ID:MSVC>:/WX>")
endif()

add_library(btsig STATIC)
add_library(btsig::btsig ALIAS btsig)
# Zephyr replaces CMAKE_C_COMPILE_FEATURES with the selected standard.
# ARM boards default to C99, so c_std_11 is unknown there. C_STANDARD still
# requests C11 on the library target (CMake C_STANDARD; Zephyr 4.0 STD_C).
set_target_properties(btsig PROPERTIES
    C_STANDARD 11
    C_STANDARD_REQUIRED ON
    C_EXTENSIONS OFF)
target_link_libraries(btsig PRIVATE btsig::warnings)
if(NOT WIN32)
    target_link_libraries(btsig PRIVATE m)
endif()

add_subdirectory(modules)

# btsig/generated is regenerated and ignored by Git. An empty enabled-name list
# is a successful configure: every characteristic symbol can be n.
btsig_add_characteristics(btsig "${CMAKE_CURRENT_SOURCE_DIR}/generated" NAMES_OUT btsig_generated_names)
foreach(btsig_generated_api IN ITEMS ad assigned_numbers characteristic_uuids descriptors enumerations service_data service_membership)
    btsig_add_generated_api("${CMAKE_CURRENT_SOURCE_DIR}/generated" "${btsig_generated_api}")
endforeach()
file(GLOB btsig_characteristic_kconfigs CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/generated/*/Kconfig")
list(FILTER btsig_characteristic_kconfigs EXCLUDE REGEX
    ".*/generated/(ad|assigned_numbers|characteristic_uuids|descriptors|enumerations|service_data|service_membership)/Kconfig$")
if(NOT btsig_characteristic_kconfigs)
    message(FATAL_ERROR
        "No generated characteristics in btsig/generated. "
        "Run `python -m tools.gss_ir.generate tools/gss_ir/characteristics.json` "
        "and `python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json`. "
        "characteristics.json is the blacklist.")
endif()
