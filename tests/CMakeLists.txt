find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter)
add_compile_definitions(NESRECOMP_HAS_FDS=1)
include_directories(${NESRECOMP_DISK_INCLUDE_DIRS})
add_subdirectory("${NESRECOMP_ROOT}/runner/cyc" nes-tests)
set(CYC_TEST_BOARD_SOURCES "${NESRECOMP_ROOT}/runner/cyc/hw_mapper.c" "${NESRECOMP_ROOT}/runner/cyc/vendor/emu2413/emu2413.c" ${NESRECOMP_DISK_SOURCES})
include("${NESRECOMP_ROOT}/runner/cyc/cyc.cmake")
# The engine's shared runtime (cmake/NesSharedRuntime.cmake, include_guard GLOBAL) was
# first included inside nes-tests, so its link_libraries() does not reach this
# directory. The board tests below compile the same engine sources (cyc_state.c and
# others include the shared cores' headers), so they link it here too.
link_libraries(nes_shared_runtime)
set(NESRECOMP_NESTED_BUILD_ARGS --toolchain "${CMAKE_CURRENT_BINARY_DIR}/nes-tests/nested_build.json")
add_executable(cyc_fds_hle_plan_test "${FDSRECOMP_ROOT}/runner/cyc/fds_hle_plan_test.c")
add_test(NAME cyc_fds_hle_plan_test COMMAND cyc_fds_hle_plan_test)
add_executable(cyc_disk_action_test "${FDSRECOMP_ROOT}/runner/cyc/disk_action_test.c" "${FDSRECOMP_ROOT}/runner/cyc/cyc_disk_action.c")
add_test(NAME cyc_disk_action_test COMMAND cyc_disk_action_test)
add_executable(cyc_fds_disk_test "${FDSRECOMP_ROOT}/runner/cyc/fds_disk_test.c")
set(NESRECOMP_FDS_FIXTURES ${CMAKE_CURRENT_BINARY_DIR}/fds_fixtures)
add_test(NAME cyc_fds_fixtures
    COMMAND ${Python3_EXECUTABLE} ${FDSRECOMP_ROOT}/tools/cyc/fds_fixtures.py
            --out ${NESRECOMP_FDS_FIXTURES})
set_tests_properties(cyc_fds_fixtures PROPERTIES FIXTURES_SETUP fds_fixtures)
add_test(NAME cyc_fds_disk_test COMMAND cyc_fds_disk_test ${NESRECOMP_FDS_FIXTURES})
set_tests_properties(cyc_fds_disk_test PROPERTIES FIXTURES_REQUIRED fds_fixtures)
add_executable(cyc_fds_board_test "${FDSRECOMP_ROOT}/runner/cyc/fds_board_test.c" "${NESRECOMP_ROOT}/runner/cyc/cpu6502.c" "${NESRECOMP_ROOT}/runner/cyc/cpu6502_interp.c" "${NESRECOMP_ROOT}/runner/cyc/hw_machine.c" ${CYC_TEST_BOARD_SOURCES}
    "${NESRECOMP_ROOT}/runner/cyc/hw_ppu.c" "${NESRECOMP_ROOT}/runner/cyc/hw_apu.c" "${NESRECOMP_ROOT}/runner/cyc/hw_palette.c" "${NESRECOMP_ROOT}/runner/cyc/cyc_trace.c" "${NESRECOMP_ROOT}/runner/cyc/cyc_ring.c" ${NESRECOMP_CYC_SCHEDULER_SOURCES} "${NESRECOMP_ROOT}/runner/cyc/cyc_native_none.c")
target_include_directories(cyc_fds_board_test PRIVATE ${NESRECOMP_CYC_INCLUDE_DIRS})
target_link_libraries(cyc_fds_board_test PRIVATE ${NESRECOMP_CYC_LIBRARIES})
set(NESRECOMP_FDS_BOARD_FIXTURES ${CMAKE_CURRENT_BINARY_DIR}/fds_board_fixtures)
add_test(NAME cyc_fds_board_fixtures
    COMMAND ${Python3_EXECUTABLE} ${FDSRECOMP_ROOT}/tools/cyc/fds_board_fixtures.py
            --out ${NESRECOMP_FDS_BOARD_FIXTURES})
set_tests_properties(cyc_fds_board_fixtures PROPERTIES FIXTURES_SETUP fds_board_fixtures)
add_test(NAME cyc_fds_board_test COMMAND cyc_fds_board_test ${NESRECOMP_FDS_BOARD_FIXTURES})
set_tests_properties(cyc_fds_board_test PROPERTIES FIXTURES_REQUIRED fds_board_fixtures)
add_executable(cyc_console_audio_test "${NESRECOMP_ROOT}/runner/cyc/console_audio_test.c" "${NESRECOMP_ROOT}/runner/cyc/cpu6502.c" "${NESRECOMP_ROOT}/runner/cyc/cpu6502_interp.c" "${NESRECOMP_ROOT}/runner/cyc/hw_machine.c" ${CYC_TEST_BOARD_SOURCES}
    "${NESRECOMP_ROOT}/runner/cyc/hw_ppu.c" "${NESRECOMP_ROOT}/runner/cyc/hw_apu.c" "${NESRECOMP_ROOT}/runner/cyc/hw_palette.c" "${NESRECOMP_ROOT}/runner/cyc/cyc_trace.c" "${NESRECOMP_ROOT}/runner/cyc/cyc_ring.c" ${NESRECOMP_CYC_SCHEDULER_SOURCES}
    "${NESRECOMP_ROOT}/runner/cyc/cyc_native_none.c")
target_include_directories(cyc_console_audio_test PRIVATE ${NESRECOMP_CYC_INCLUDE_DIRS})
target_link_libraries(cyc_console_audio_test PRIVATE ${NESRECOMP_CYC_LIBRARIES})
add_test(NAME cyc_console_audio_test COMMAND cyc_console_audio_test ${NESRECOMP_FDS_BOARD_FIXTURES})
set_tests_properties(cyc_console_audio_test PROPERTIES FIXTURES_REQUIRED fds_board_fixtures)
add_test(NAME cyc_ramview_test
    COMMAND ${Python3_EXECUTABLE} ${NESRECOMP_ROOT}/tools/cyc/test_cyc_ramviews.py
            --recompiler $<TARGET_FILE:NESRecomp> --interp $<TARGET_FILE:cyc_interp>
            --out ${CMAKE_CURRENT_BINARY_DIR}/ramview_test ${NESRECOMP_NESTED_BUILD_ARGS})
add_test(NAME cyc_mods_test
    COMMAND ${Python3_EXECUTABLE} ${NESRECOMP_ROOT}/tools/cyc/test_cyc_mods.py
            --recompiler $<TARGET_FILE:NESRecomp> --out ${CMAKE_CURRENT_BINARY_DIR}/mods_test ${NESRECOMP_NESTED_BUILD_ARGS})
add_test(NAME cyc_fds_saves
    COMMAND ${Python3_EXECUTABLE} ${FDSRECOMP_ROOT}/tools/cyc/test_cyc_fds_saves.py
            --host $<TARGET_FILE:cyc_interp> --out ${CMAKE_CURRENT_BINARY_DIR}/fds_saves)
add_test(NAME cyc_fds_audio_test
    COMMAND ${Python3_EXECUTABLE} ${FDSRECOMP_ROOT}/tools/cyc/test_cyc_fds_audio.py
            --recompiler $<TARGET_FILE:NESRecomp> --interp $<TARGET_FILE:cyc_interp>
            --out ${CMAKE_CURRENT_BINARY_DIR}/fds_audio_test ${NESRECOMP_NESTED_BUILD_ARGS})
add_test(NAME cyc_fds_hle_test
    COMMAND ${Python3_EXECUTABLE} ${FDSRECOMP_ROOT}/tools/cyc/test_cyc_fds_hle.py
            --recompiler $<TARGET_FILE:NESRecomp> --interp $<TARGET_FILE:cyc_interp>
            --out ${CMAKE_CURRENT_BINARY_DIR}/fds_hle_test ${NESRECOMP_NESTED_BUILD_ARGS})
add_test(NAME cyc_disk_action_run
    COMMAND ${Python3_EXECUTABLE} ${NESRECOMP_ROOT}/tools/cyc/test_cyc_disk_action.py
            --interp $<TARGET_FILE:cyc_interp> --out ${CMAKE_CURRENT_BINARY_DIR}/disk_action_run)
add_test(NAME cyc_console_audio_pcm
    COMMAND ${Python3_EXECUTABLE} ${NESRECOMP_ROOT}/tools/cyc/test_cyc_console_audio.py
            --recompiler $<TARGET_FILE:NESRecomp> --interp $<TARGET_FILE:cyc_interp>
            --out ${CMAKE_CURRENT_BINARY_DIR}/console_audio_test ${NESRECOMP_NESTED_BUILD_ARGS})

get_property(fds_tests DIRECTORY PROPERTY TESTS)
set_tests_properties(${fds_tests} PROPERTIES ENVIRONMENT
    "PYTHONPATH=${FDSRECOMP_ROOT}/tools/cyc;NESRECOMP_TEST_DISK_TOOLS=${FDSRECOMP_ROOT}/tools/cyc;NESRECOMP_ROOT=${NESRECOMP_ROOT};NESRECOMP_TEST_RUNTIME=${FDSRECOMP_ROOT}/runner/cyc")
add_test(NAME fds_native_runtime COMMAND ${Python3_EXECUTABLE}
    "${FDSRECOMP_ROOT}/tools/cyc/test_cyc_fds_runtime.py"
    --recompiler $<TARGET_FILE:NESRecomp> --interp $<TARGET_FILE:cyc_interp>
    --out "${CMAKE_CURRENT_BINARY_DIR}/native-runtime" ${NESRECOMP_NESTED_BUILD_ARGS})
set_tests_properties(fds_native_runtime PROPERTIES ENVIRONMENT "NESRECOMP_ROOT=${NESRECOMP_ROOT}")
