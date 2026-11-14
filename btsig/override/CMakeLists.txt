# A handwritten codec here replaces the generated codec of the same directory name.
btsig_add_characteristics(btsig "${CMAKE_CURRENT_SOURCE_DIR}" NAMES_OUT btsig_override_names)
set(btsig_override_names "${btsig_override_names}" PARENT_SCOPE)
