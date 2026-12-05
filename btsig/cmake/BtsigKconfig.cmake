# Load btsig/Kconfig unless Zephyr already did. Characteristic symbols become
# CMake variables that btsig_sources_ifdef reads. A "# CONFIG_FOO is not set"
# line leaves that variable unset.

if(ZEPHYR_BASE)
    return()
endif()

set(BTSIG_SRCTREE "${CMAKE_CURRENT_SOURCE_DIR}/..")
cmake_path(ABSOLUTE_PATH BTSIG_SRCTREE NORMALIZE)

if(NOT DEFINED Python3_EXECUTABLE AND EXISTS "${BTSIG_SRCTREE}/.venv/bin/python")
    set(Python3_EXECUTABLE "${BTSIG_SRCTREE}/.venv/bin/python" CACHE FILEPATH
        "Interpreter with the project kconfiglib install")
endif()
find_package(Python3 REQUIRED COMPONENTS Interpreter)

set(BTSIG_DOTCONFIG "${CMAKE_BINARY_DIR}/.config")
set(BTSIG_AUTOCONF "${CMAKE_BINARY_DIR}/btsig/autoconf.h")
set(BTSIG_KCONFIG_COMMAND
    "${Python3_EXECUTABLE}"
    "${BTSIG_SRCTREE}/tools/kconfig/configure.py"
    "${CMAKE_CURRENT_SOURCE_DIR}/Kconfig"
    "${BTSIG_SRCTREE}"
    "${BTSIG_DOTCONFIG}"
    "${BTSIG_AUTOCONF}")
if(CONF_FILE)
    list(APPEND BTSIG_KCONFIG_COMMAND ${CONF_FILE})
endif()

execute_process(
    COMMAND ${BTSIG_KCONFIG_COMMAND}
    RESULT_VARIABLE BTSIG_KCONFIG_RESULT
    ERROR_VARIABLE BTSIG_KCONFIG_ERROR
    ERROR_STRIP_TRAILING_WHITESPACE)
if(NOT BTSIG_KCONFIG_RESULT EQUAL 0)
    message(FATAL_ERROR "Kconfig configuration failed:\n${BTSIG_KCONFIG_ERROR}")
endif()

set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${BTSIG_DOTCONFIG}"
    "${BTSIG_AUTOCONF}"
    "${CMAKE_CURRENT_SOURCE_DIR}/Kconfig"
    "${CMAKE_CURRENT_SOURCE_DIR}/generated/Kconfig")

file(STRINGS "${BTSIG_DOTCONFIG}" BTSIG_CONFIG_LINES)
foreach(btsig_config_line IN LISTS BTSIG_CONFIG_LINES)
    if(btsig_config_line MATCHES "^(CONFIG_[A-Za-z0-9_]+)=(.*)\$")
        set("${CMAKE_MATCH_1}" "${CMAKE_MATCH_2}" CACHE INTERNAL "From ${BTSIG_DOTCONFIG}" FORCE)
    elseif(btsig_config_line MATCHES "^# (CONFIG_[A-Za-z0-9_]+) is not set\$")
        unset("${CMAKE_MATCH_1}" CACHE)
    endif()
endforeach()

execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c "import menuconfig; print(menuconfig.__file__)"
    OUTPUT_VARIABLE BTSIG_MENUCONFIG_PY
    OUTPUT_STRIP_TRAILING_WHITESPACE
    COMMAND_ERROR_IS_FATAL ANY)

if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    set(BTSIG_MENUCONFIG_TARGET menuconfig)
else()
    set(BTSIG_MENUCONFIG_TARGET btsig_menuconfig)
endif()

add_custom_target(${BTSIG_MENUCONFIG_TARGET}
    COMMAND "${CMAKE_COMMAND}" -E env
        "srctree=${BTSIG_SRCTREE}"
        "KCONFIG_CONFIG=${BTSIG_DOTCONFIG}"
        "${Python3_EXECUTABLE}" "${BTSIG_MENUCONFIG_PY}" "${CMAKE_CURRENT_SOURCE_DIR}/Kconfig"
    USES_TERMINAL
    VERBATIM)
