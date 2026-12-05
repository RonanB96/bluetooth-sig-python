string(REPLACE "|" ";" runtime_sources "${RUNTIME_SOURCES}")
string(REPLACE "|" ";" tested_sources "${TESTED_SOURCES}")

foreach(source IN LISTS runtime_sources)
    list(FIND tested_sources "${source}" found)
    if(found EQUAL -1)
        message(FATAL_ERROR "Missing focused unit-test target for ${source}")
    endif()
endforeach()

list(LENGTH runtime_sources runtime_count)
list(LENGTH tested_sources tested_count)
if(NOT runtime_count EQUAL tested_count)
    message(FATAL_ERROR
        "Unit-test manifest mismatch: ${tested_count} registered production sources for ${runtime_count} runtime sources")
endif()

message(STATUS "${runtime_count} handwritten runtime translation units have focused unit tests")
