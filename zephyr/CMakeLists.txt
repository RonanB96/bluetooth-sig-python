# Thin Zephyr glue. The codec remains the host C11 library.
if(CONFIG_BTSIG)
    add_subdirectory("${ZEPHYR_CURRENT_MODULE_DIR}/btsig" "${CMAKE_CURRENT_BINARY_DIR}/btsig")
    target_link_libraries(btsig PRIVATE zephyr_interface)
    zephyr_link_libraries(btsig)
endif()
