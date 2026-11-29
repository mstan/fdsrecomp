cmake_minimum_required(VERSION 3.20)
project(FDSRecomp C)
include(../cmake/provider.cmake)
add_subdirectory("${NESRECOMP_ROOT}/recompiler" nes-compiler)
