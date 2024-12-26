project(msinsight)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_C_STANDARD 11)
aux_source_directory(./src CORE_SRC)
set(LIBRARY_OUTPUT_PATH ${PROJECT_ROOT_DIR}/output/lib)
add_library(${PROJECT_NAME} SHARED ${CORE_SRC})
target_include_directories(${PROJECT_NAME} PUBLIC ./include)
target_include_directories(${PROJECT_NAME} PRIVATE ./src)
if (CMAKE_SYSTEM_NAME STREQUAL "Linux")
    target_link_libraries(${PROJECT_NAME} PUBLIC dl)
    target_link_libraries(${PROJECT_NAME} PUBLIC stdc++fs)
endif ()

if (${CMAKE_BUILD_TYPE} MATCHES "Debug")
    target_compile_options(${PROJECT_NAME} PRIVATE -g -O0)
endif ()


