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
target_compile_features(btsig PUBLIC c_std_11)
set_target_properties(btsig PROPERTIES C_EXTENSIONS OFF)
target_link_libraries(btsig PRIVATE btsig::warnings)
if(NOT WIN32)
    target_link_libraries(btsig PRIVATE m)
endif()

add_subdirectory(modules)

# btsig/generated is regenerated and ignored by Git, so its sources are added here.
btsig_add_characteristics(btsig "${CMAKE_CURRENT_SOURCE_DIR}/generated" NAMES_OUT btsig_generated_names)
if(NOT btsig_generated_names)
    message(FATAL_ERROR
        "No generated characteristics in btsig/generated. "
        "Run `python -m tools.gss_ir.generate tools/gss_ir/characteristics.json` "
        "and `python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json`. "
        "characteristics.json is the blacklist.")
endif()
