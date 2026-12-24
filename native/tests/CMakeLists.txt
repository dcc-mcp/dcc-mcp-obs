cmake_minimum_required(VERSION 3.20)

project(dcc_mcp_obs_native_contract_tests LANGUAGES CXX)

include(CTest)
find_package(Threads REQUIRED)

add_executable(ui-task-gate-contract ui-task-gate-test.cpp)
target_compile_features(ui-task-gate-contract PRIVATE cxx_std_17)
target_link_libraries(ui-task-gate-contract PRIVATE Threads::Threads)

add_executable(dcc-mcp-menu-model-contract dcc-mcp-menu-model-test.cpp)
target_compile_features(dcc-mcp-menu-model-contract PRIVATE cxx_std_17)

add_executable(scene-recording-dimensions-contract scene-recording-dimensions-test.cpp)
target_compile_features(scene-recording-dimensions-contract PRIVATE cxx_std_17)

add_executable(recording-timecode-contract recording-timecode-test.cpp)
target_compile_features(recording-timecode-contract PRIVATE cxx_std_17)

add_executable(window-rebind-ownership-contract window-rebind-ownership-test.cpp)
target_compile_features(window-rebind-ownership-contract PRIVATE cxx_std_17)

if(MSVC)
  target_compile_options(ui-task-gate-contract PRIVATE /W4 /WX)
  target_compile_options(dcc-mcp-menu-model-contract PRIVATE /W4 /WX)
  target_compile_options(scene-recording-dimensions-contract PRIVATE /W4 /WX)
  target_compile_options(recording-timecode-contract PRIVATE /W4 /WX)
  target_compile_options(window-rebind-ownership-contract PRIVATE /W4 /WX)
else()
  target_compile_options(ui-task-gate-contract PRIVATE -Wall -Wextra -Werror)
  target_compile_options(dcc-mcp-menu-model-contract PRIVATE -Wall -Wextra -Werror)
  target_compile_options(scene-recording-dimensions-contract PRIVATE -Wall -Wextra -Werror)
  target_compile_options(recording-timecode-contract PRIVATE -Wall -Wextra -Werror)
  target_compile_options(window-rebind-ownership-contract PRIVATE -Wall -Wextra -Werror)
endif()

add_test(NAME ui-task-gate-contract COMMAND ui-task-gate-contract)
add_test(NAME dcc-mcp-menu-model-contract COMMAND dcc-mcp-menu-model-contract)
add_test(NAME scene-recording-dimensions-contract COMMAND scene-recording-dimensions-contract)
add_test(NAME recording-timecode-contract COMMAND recording-timecode-contract)
add_test(NAME window-rebind-ownership-contract COMMAND window-rebind-ownership-contract)
