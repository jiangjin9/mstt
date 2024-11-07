project(MindStudioBoard)

aux_source_directory(. MAIN_SRC)
aux_source_directory(httpServer MAIN_SRC)

list(APPEND MAIN_SRC
        ${MAIN_SRC}
        ${U_SOCKETS_SRC})
add_executable(${PROJECT_NAME} ${MAIN_SRC})
if (CMAKE_BUILD_TYPE STREQUAL "Debug")
    target_compile_options(${PROJECT_NAME} PRIVATE -g -O0)
endif ()
target_include_directories(${PROJECT_NAME} PRIVATE ${MAIN_INCLUDE})

target_link_libraries(${PROJECT_NAME} MindStudioBoardCore)
target_link_libraries(${PROJECT_NAME} uv_a)