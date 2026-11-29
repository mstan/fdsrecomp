include_guard(GLOBAL)
get_filename_component(FDSRECOMP_ROOT "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
if(NOT NESRECOMP_ROOT AND DEFINED ENV{NESRECOMP_ROOT})
    set(NESRECOMP_ROOT "$ENV{NESRECOMP_ROOT}" CACHE PATH "Pinned NES engine")
endif()
set(NESRECOMP_ROOT "${FDSRECOMP_ROOT}/external/nesrecomp" CACHE PATH "Pinned NES engine")
if(NOT EXISTS "${NESRECOMP_ROOT}/runner/cyc/cyc.cmake")
    message(FATAL_ERROR "Initialize external/nesrecomp before configuring fdsrecomp.")
endif()
set(NESRECOMP_DISK_INCLUDE_DIRS "${FDSRECOMP_ROOT}/common" "${FDSRECOMP_ROOT}/runner/cyc" "${FDSRECOMP_ROOT}/recompiler" "${NESRECOMP_ROOT}/common" "${NESRECOMP_ROOT}/runner/cyc")
set(NESRECOMP_DISK_SOURCES
    "${FDSRECOMP_ROOT}/runner/cyc/hw_fds.c"
    "${FDSRECOMP_ROOT}/runner/cyc/hw_fds_audio.c"
    "${FDSRECOMP_ROOT}/runner/cyc/hw_fds_hle.c"
    "${FDSRECOMP_ROOT}/runner/cyc/cyc_fds_bios.c"
    "${FDSRECOMP_ROOT}/runner/cyc/cyc_disk_action.c")
set(NESRECOMP_DISK_BIOS_SOURCE "${FDSRECOMP_ROOT}/runner/cyc/cyc_fds_bios.c")
set(NESRECOMP_DISK_TOOLS_DIR "${FDSRECOMP_ROOT}/tools/cyc")
set(NESRECOMP_DISK_RUNTIME_DIR "${FDSRECOMP_ROOT}/runner/cyc")
