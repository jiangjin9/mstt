set(SRC_HOME_DIR ${HOME_DIR}/src)
aux_source_directory(plugin SCALAR_SRC_LIST)
aux_source_directory(plugin/Handler SCALAR_SRC_LIST)
aux_source_directory(parser SCALAR_SRC_LIST)
aux_source_directory(GraphLine SCALAR_SRC_LIST)
aux_source_directory(GraphLine/Smoother SCALAR_SRC_LIST)
aux_source_directory(GraphLine/LineOp SCALAR_SRC_LIST)
aux_source_directory(${PROJECT_ROOT_DIR}/proto SCALAR_SRC_LIST)
aux_source_directory(defs SCALAR_SRC_LIST)
aux_source_directory(FileManager SCALAR_SRC_LIST)
aux_source_directory(GraphManager SCALAR_SRC_LIST)
aux_source_directory(Util SCALAR_SRC_LIST)
set(LOG_SRC ${PROJECT_ROOT_DIR}/plugin_core/src/Logger.cpp)

list(APPEND ${PROJECT_NAME}_SRC
        ${PROTO_SRC}
        ${SCALAR_SRC_LIST})
include_directories(${SRC_HOME_DIR}
        ${SRC_HOME_DIR}/plugin
        ${SRC_HOME_DIR}/parser
        ${SRC_HOME_DIR}/GraphLine
        ${SRC_HOME_DIR}/GraphLine/SmoothingLine
        ${SRC_HOME_DIR}/GraphLine/LineOp
        ${PROJECT_ROOT_DIR}/proto
        ${PROJECT_ROOT_DIR}
        ${PROJECT_ROOT_DIR}/plugin_core/src
)
add_library(${PROJECT_NAME} SHARED ${${PROJECT_NAME}_SRC} ${LOG_SRC})
target_include_directories(${PROJECT_NAME} PRIVATE ${${PROJECT_NAME}_H})
target_include_directories(${PROJECT_NAME} PRIVATE ${rapidjson_INC})
if (${CMAKE_BUILD_TYPE} MATCHES "Debug")
    target_compile_options(${PROJECT_NAME} PRIVATE -O0 -g)
endif ()
target_include_directories(${PROJECT_NAME} PRIVATE ${PROJECT_ROOT_DIR}/plugin_core/include)
target_link_libraries(${PROJECT_NAME} PRIVATE mindboard::protobuf)
target_include_directories(${PROJECT_NAME} PRIVATE ${PROJECT_ROOT_DIR}/rapidjson/include/rapidjson)

target_link_directories(${PROJECT_NAME} PUBLIC ${PROJECT_ROOT_DIR}/output/lib)
target_link_libraries(${PROJECT_NAME} PUBLIC msinsight)
if (${CMAKE_SYSTEM_NAME} MATCHES "Linux")
    target_link_libraries(${PROJECT_NAME} PRIVATE stdc++fs)
endif ()

#--------  test  --------
if (CMAKE_BUILD_TYPE STREQUAL "Debug")
    enable_testing()
    set(CMAKE_C_FLAGS_PROFILE --coverage)
    set(CMAKE_CXX_FLAGS_PROFILE --coverage)
    set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fprofile-arcs -ftest-coverage")
    message(INFO "Open UT:${CMAKE_BUILD_TYPE}")
    aux_source_directory(test TEST_SRC)
    aux_source_directory(test/defsTest TEST_SRC)
    aux_source_directory(test/FileTest TEST_SRC)
    aux_source_directory(test/GraphLineTest TEST_SRC)
    aux_source_directory(test/GraphManagerTest TEST_SRC)
    aux_source_directory(test/ParserTest TEST_SRC)
    aux_source_directory(test/PluginTest TEST_SRC)
    list(APPEND ${PROJECT_NAME}_TEST_SRC
            ${${PROJECT_NAME}_SRC}
            ${TEST_SRC})
    list(APPEND ${PROJECT_NAME}_TEST_H
            ${${PROJECT_NAME}_H})
    add_executable(${PROJECT_NAME}_test ${${PROJECT_NAME}_TEST_SRC})
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${${PROJECT_NAME}_TEST_H})
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${PROJECT_ROOT_DIR}/plugin_core/include)
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/test)
    if (CMAKE_SYSTEM_NAME STREQUAL "Linux")
        target_link_libraries(${PROJECT_NAME}_test PRIVATE stdc++fs)
    endif ()
    target_link_libraries(${PROJECT_NAME}_test PRIVATE mindboard::protobuf)
    target_link_libraries(${PROJECT_NAME}_test PUBLIC gtest_main gmock_main)
    target_link_libraries(${PROJECT_NAME}_test PRIVATE mindboard::protobuf)
    target_link_directories(${PROJECT_NAME} PUBLIC ${PROJECT_ROOT_DIR}/output/lib)
    target_link_libraries(${PROJECT_NAME}_test PUBLIC msinsight)
endif ()