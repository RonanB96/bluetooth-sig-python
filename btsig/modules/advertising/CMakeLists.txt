target_sources(btsig PRIVATE src/advertising.c src/builder.c src/parsed.c)
target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")
