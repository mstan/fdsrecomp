# FDS provider for standalone generated-program fixtures.
include("${CMAKE_CURRENT_LIST_DIR}/../../cmake/provider.cmake")
add_compile_definitions(NESRECOMP_HAS_FDS=1)
include("${NESRECOMP_ROOT}/runner/cyc/cyc.cmake")
