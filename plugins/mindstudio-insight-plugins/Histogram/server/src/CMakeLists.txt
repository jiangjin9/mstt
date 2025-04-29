set(SRC_HOME_DIR ${HOME_DIR}/src)
aux_source_directory(defs HISTOGRAM_SRC_LIST)
aux_source_directory(handler HISTOGRAM_SRC_LIST)
aux_source_directory(histogramManager HISTOGRAM_SRC_LIST)
aux_source_directory(histoParser HISTOGRAM_SRC_LIST)
aux_source_directory(viewManager HISTOGRAM_SRC_LIST)
aux_source_directory(plugin HISTOGRAM_SRC_LIST)
aux_source_directory(${PROJECT_ROOT_DIR}/proto HISTOGRAM_SRC_LIST)

set(LOG_SRC ${PROJECT_ROOT_DIR}/plugin_core/src/Logger.cpp)

list(APPEND ${PROJECT_NAME}_SRC
        ${PROTO_SRC}
        ${HISTOGRAM_SRC_LIST}
        ${LOG_SRC})
include_directories(${SRC_HOME_DIR}
                    ${SRC_HOME_DIR}/parser
                    ${PROJECT_ROOT_DIR}/proto
                    ${PROJECT_ROOT_DIR}
                    ${SRC_HOME_DIR}/defs
                    ${SRC_HOME_DIR}/handler
                    ${SRC_HOME_DIR}/histoParser
                    ${SRC_HOME_DIR}/viewManager
                    ${SRC_HOME_DIR}/plugin

)
set(LIBRARY_OUTPUT_PATH ${LIBRARY_OUTPUT_PATH}/${PROJECT_NAME})
add_library(${PROJECT_NAME} SHARED ${${PROJECT_NAME}_SRC}
        utils/FileUtils.h
        handler/GetHistoDataRequestHandler.h
        handler/GetHistoDataRequestHandler.cpp
        handler/GetNewFilesRequestHandler.h
        handler/GetNewFilesRequestHandler.cpp
        handler/AddImportFileRequestHandler.cpp
        handler/AddImportFileRequestHandler.h
        handler/ImportRequestHandler.h
        viewManager/FileMonitor.h
        histoParser/MindsporeParser.h
        histoParser/MindsporeParser.cpp)
target_include_directories(${PROJECT_NAME} PRIVATE ${${PROJECT_NAME}_H})
target_include_directories(${PROJECT_NAME} PRIVATE ${PROJECT_ROOT_DIR}/rapidjson/include/rapidjson)
if (${CMAKE_BUILD_TYPE} MATCHES "Debug")
    message(STATUS "Open Debug Info")
    target_compile_options(${PROJECT_NAME} PRIVATE -O0 -g)
endif ()
target_include_directories(${PROJECT_NAME} PRIVATE ${PROJECT_ROOT_DIR}/plugin_core/include)
target_link_libraries(${PROJECT_NAME} PRIVATE ${PROJECT_ROOT_DIR}/output/lib/libmsinsight.so)
target_link_libraries(${PROJECT_NAME} PRIVATE mindboard::protobuf)
set(CMAKE_CXX_VISIBILITY_PRESET  default)
if (${CMAKE_SYSTEM_NAME} MATCHES "Linux")
    target_link_libraries(${PROJECT_NAME} PRIVATE stdc++fs)
endif ()

#--------  test  --------

if (ENABLE_TESTCASES OR ENABLE_CPP_ST)
    enable_testing()
    aux_source_directory(test TEST_SRC)
    aux_source_directory(${PROJECT_ROOT_DIR}/plugin_core/src TEST_SRC)
    list(APPEND ${PROJECT_NAME}_TEST_SRC
            ${${PROJECT_NAME}_SRC}
            ${TEST_SRC})
    list(APPEND ${PROJECT_NAME}_TEST_H
            ${${PROJECT_NAME}_H})
    add_executable(${PROJECT_NAME}_test ${${PROJECT_NAME}_TEST_SRC})
    message(STATUS "Dir:${PROJECT_ROOT_DIR}")
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${${PROJECT_NAME}_TEST_H})
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${PROJECT_ROOT_DIR}/plugin_core/include)
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${PROJECT_ROOT_DIR})
    target_include_directories(${PROJECT_NAME}_test PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/plugin)
    #    if (CMAKE_SYSTEM_NAME STREQUAL "Linux")
    message(STATUS "Open Debug ${CMAKE_BUILD_TYPE}")
        target_link_libraries(${PROJECT_NAME}_test PRIVATE stdc++fs)
    #    endif ()
    target_link_libraries(${PROJECT_NAME}_test PRIVATE mindboard::protobuf)
    target_link_libraries(${PROJECT_NAME}_test PUBLIC gtest_main gmock_main)
    target_link_libraries(${PROJECT_NAME}_test PUBLIC ${PROJECT_ROOT_DIR}/output/lib/libmsinsight.so)
    target_link_libraries(${PROJECT_NAME}_test PRIVATE mindboard::protobuf)
    if (${CMAKE_BUILD_TYPE} STREQUAL "Debug")
        target_compile_options(${PROJECT_NAME}_test PRIVATE -O0 -g)
    endif ()

    set_target_properties(${PROJECT_NAME}_test PROPERTIES EXCLUDE_FROM_ALL true)
endif ()