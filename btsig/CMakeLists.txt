cmake_minimum_required(VERSION 3.24)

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
add_subdirectory(override)
add_subdirectory(generated)
