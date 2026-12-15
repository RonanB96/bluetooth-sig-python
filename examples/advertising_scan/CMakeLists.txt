cmake_minimum_required(VERSION 3.24)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type")
endif()

project(btsig_advertising_scan LANGUAGES C)

if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux")
    message(FATAL_ERROR "advertising_scan currently requires a Linux Bluetooth controller and BlueZ")
endif()

find_path(BTSIG_BLUEZ_INCLUDE_DIR NAMES bluetooth/hci.h REQUIRED)
find_library(BTSIG_BLUEZ_LIBRARY NAMES bluetooth REQUIRED)

add_subdirectory(
    "${CMAKE_CURRENT_SOURCE_DIR}/../../btsig"
    "${CMAKE_CURRENT_BINARY_DIR}/btsig"
)

add_executable(advertising_scan c/main.c)
target_include_directories(advertising_scan PRIVATE "${BTSIG_BLUEZ_INCLUDE_DIR}")
target_link_libraries(
    advertising_scan
    PRIVATE
        btsig::btsig
        btsig::warnings
        "${BTSIG_BLUEZ_LIBRARY}"
)
