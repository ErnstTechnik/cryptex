# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
#
# CMake is only the conductor: it names the tests. The work is done by the scripts of tools/ and model/, which run alone without CMake.
#   cmake --preset default
#   ctest --preset unit       the unit tests of the pure-Python plans (a fraction of a second, no FreeCAD)
#   ctest --preset fast       + the checks, the register of details, privacy, tool help, the FreeCAD canary
#   ctest --preset mutation   every check must be able to fail (tools/mutate.py)
#   ctest --preset full       everything but the mutations
cmake_minimum_required(VERSION 3.20)
project(cryptex LANGUAGES NONE)
enable_testing()

find_program(PYTHON_EXE NAMES python3 python REQUIRED)
find_program(BASH_EXE bash REQUIRED)
find_program(FREECAD_CMD NAMES freecad.cmd FreeCADCmd freecadcmd)
set(ENV_PY ${CMAKE_COMMAND} -E env PYTHONDONTWRITEBYTECODE=1)

add_test(NAME unit_tests COMMAND ${ENV_PY} ${PYTHON_EXE} -m unittest discover -s tests WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME checks COMMAND ${ENV_PY} ${PYTHON_EXE} model/checks.py WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME details COMMAND ${ENV_PY} ${PYTHON_EXE} tools/check_details.py WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME privacy COMMAND ${BASH_EXE} tools/check_privacy.sh WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME tool_help COMMAND ${ENV_PY} ${BASH_EXE} tools/check_help.sh WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(unit_tests PROPERTIES LABELS "unit;fast")
set_tests_properties(checks details privacy tool_help PROPERTIES LABELS "fast")
if(FREECAD_CMD)
  add_test(NAME canary COMMAND ${CMAKE_COMMAND} -E env FREECAD_CMD=${FREECAD_CMD} ${PYTHON_EXE} tools/canary.py WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
  add_test(NAME canary_can_fail COMMAND ${CMAKE_COMMAND} -E env FREECAD_CMD=${FREECAD_CMD} ${PYTHON_EXE} tools/canary.py --break solid_volumes WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
  set_tests_properties(canary canary_can_fail PROPERTIES LABELS "fast")
  add_test(NAME cryptex COMMAND ${CMAKE_COMMAND} -E env FREECAD_CMD=${FREECAD_CMD} ${PYTHON_EXE} tools/build.py WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
  if(EXISTS ${CMAKE_SOURCE_DIR}/bench/parameters_bench.toml)          # the test pieces are not part of every copy of this repository
    add_test(NAME bench001 COMMAND ${CMAKE_COMMAND} -E env FREECAD_CMD=${FREECAD_CMD} ${PYTHON_EXE} tools/build.py --bench 001 WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    add_test(NAME bench005r COMMAND ${CMAKE_COMMAND} -E env FREECAD_CMD=${FREECAD_CMD} ${PYTHON_EXE} tools/build.py --bench 005r WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    add_test(NAME bench005 COMMAND ${CMAKE_COMMAND} -E env FREECAD_CMD=${FREECAD_CMD} ${PYTHON_EXE} tools/build.py --bench 005 WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
  endif()
else()
  message(WARNING "FreeCAD without its interface not found (freecad.cmd): the canary tests are not registered")
endif()
add_test(NAME mutation COMMAND ${ENV_PY} ${PYTHON_EXE} tools/mutate.py WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(mutation PROPERTIES LABELS "mutation")
