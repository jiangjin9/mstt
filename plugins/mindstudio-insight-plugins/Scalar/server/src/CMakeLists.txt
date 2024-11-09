file(GLOB_RECURSE PROTO_FILE RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "proto/*.proto")
set(SRC_HOME_DIR ${HOME_DIR}/src)
message(.)
ms_protobuf_generate(${HOME_DIR}/src/proto PROTO_SRC PROTO_H ${PROTO_FILE})

aux_source_directory(plugin SCALAR_SRC_LIST)
aux_source_directory(plugin/Handler SCALAR_SRC_LIST)
aux_source_directory(parser SCALAR_SRC_LIST)
aux_source_directory(proto SCALAR_SRC_LIST)
aux_source_directory(defs SCALAR_SRC_LIST)
aux_source_directory(FileManager SCALAR_SRC_LIST)
aux_source_directory(GraphManager SCALAR_SRC_LIST)
aux_source_directory(Util SCALAR_SRC_LIST)
aux_source_directory(${PROJECT_ROOT_DIR}/plugin_core/src SCALAR_SRC_LIST)

list(APPEND ${PROJECT_NAME}_SRC
        ${PROTO_SRC}
        ${SCALAR_SRC_LIST})
include_directories(${SRC_HOME_DIR}
                    ${SRC_HOME_DIR}/plugin
                    ${SRC_HOME_DIR}/parser
                    ${SRC_HOME_DIR}/proto
)
set(LIBRARY_OUTPUT_PATH ${LIBRARY_OUTPUT_PATH}/${PROJECT_NAME})
add_library(${PROJECT_NAME} SHARED ${${PROJECT_NAME}_SRC})
target_include_directories(${PROJECT_NAME} PRIVATE ${${PROJECT_NAME}_H})
target_include_directories(${PROJECT_NAME} PRIVATE ${rapidjson_INC})
if (${CMAKE_BUILD_TYPE} MATCHES "Debug")
    target_compile_options(${PROJECT_NAME} PRIVATE -O0 -g)
endif ()
target_include_directories(${PROJECT_NAME} PRIVATE ${PROJECT_ROOT_DIR}/plugin_core/include)
target_link_libraries(${PROJECT_NAME} PRIVATE ${PROJECT_ROOT_DIR}/plugin_core/lib/libmsinsight.so)
target_link_libraries(${PROJECT_NAME} PRIVATE mindboard::protobuf)
set(CMAKE_CXX_VISIBILITY_PRESET  default)
if (${CMAKE_SYSTEM_NAME} MATCHES "Linux")
    target_link_libraries(${PROJECT_NAME} PRIVATE stdc++fs)
endif ()

#--------  test  --------

if (ENABLE_TESTCASES OR ENABLE_CPP_ST)
    enable_testing()
    aux_source_directory(test TEST_SRC)
    list(APPEND ${PROJECT_NAME}_TEST_SRC
            ${${PROJECT_NAME}_SRC}
            ${TEST_SRC})
    list(APPEND ${PROJECT_NAME}_TEST_H
            ${${PROJECT_NAME}_H})
    add_executable(${PROJECT_NAME}_test ${${PROJECT_NAME}_TEST_SRC})
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${${PROJECT_NAME}_TEST_H})
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${PROJECT_ROOT_DIR}/plugin_core/include)
    if (CMAKE_SYSTEM_NAME STREQUAL "Linux")
        target_link_libraries(${PROJECT_NAME}_test PRIVATE stdc++fs)
    endif ()
    target_link_libraries(${PROJECT_NAME}_test PRIVATE mindboard::protobuf)
    target_link_libraries(${PROJECT_NAME}_test PUBLIC gtest_main gmock_main)
    target_link_libraries(${PROJECT_NAME}_test PUBLIC ${PROJECT_ROOT_DIR}/plugin_core/lib/libmsinsight.so)
    target_link_libraries(${PROJECT_NAME}_test PRIVATE mindboard::protobuf)
    if (CMAKE_BUILD_TYPE STREQUAL "Debug")
        target_compile_options(${PROJECT_NAME}_test PRIVATE -O0 -g)
    endif ()

    set_target_properties(${PROJECT_NAME}_test PROPERTIES EXCLUDE_FROM_ALL true)
endif ()