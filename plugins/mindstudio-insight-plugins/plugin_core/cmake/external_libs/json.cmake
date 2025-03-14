if(ENABLE_GITEE OR ENABLE_GITEE_EULER) # Channel GITEE_EULER is NOT supported now, use GITEE instead.
    set(GIT_REPOSITORY "https://gitee.com/wangyunkai1/RapidJSON.git")
    set(TAG "v1.1.0_without_gtest")
    set(INCLUDE "./include/rapidjson")
else()
    set(GIT_REPOSITORY "http://github.com/Tencent/rapidjson.git")
    set(TAG "6089180ecb704cb2b136777798fa1be303618975")
    set(INCLUDE "./include/rapidjson")
endif()


insight_add_pkg(rapidjson
        GIT_TAG ${TAG}
        HEAD_ONLY ${INCLUDE}
        GIT_REPOSITORY ${GIT_REPOSITORY}
        SHA256 ${SHA256}
)
include_directories(${rapidjson_INC})
add_library(mindspore::json ALIAS rapidjson)