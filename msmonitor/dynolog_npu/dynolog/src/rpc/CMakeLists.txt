# Copyright (c) Meta Platforms, Inc. and affiliates.

# 设置OpenSSL静态链接
set(OPENSSL_USE_STATIC_LIBS TRUE)
set(OPENSSL_MSVC_STATIC_RT TRUE)

# 查找OpenSSL静态库
find_package(OpenSSL REQUIRED)
if(NOT OPENSSL_LIBRARIES)
    message(FATAL_ERROR "OpenSSL libraries not found")
endif()

add_library(dynolog_rpc_lib STATIC
    SimpleJsonServer.cpp SimpleJsonServer.h
    ${CMAKE_CURRENT_SOURCE_DIR}/../ServiceHandler.h
)
target_include_directories(dynolog_rpc_lib
    INTERFACE ${CMAKE_CURRENT_SOURCE_DIR}
)

target_include_directories(dynolog_rpc_lib
    PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/..
)
target_link_libraries(dynolog_rpc_lib PRIVATE dynolog_lib)
target_link_libraries(dynolog_rpc_lib PUBLIC gflags::gflags)
target_link_libraries(dynolog_rpc_lib PUBLIC glog::glog)
target_link_libraries(dynolog_rpc_lib PUBLIC nlohmann_json::nlohmann_json)
target_link_libraries(dynolog_rpc_lib PUBLIC fmt::fmt)

# 静态链接OpenSSL
target_link_libraries(dynolog_rpc_lib PRIVATE 
    -Wl,--whole-archive
    ${OPENSSL_LIBRARIES}
    -Wl,--no-whole-archive
)