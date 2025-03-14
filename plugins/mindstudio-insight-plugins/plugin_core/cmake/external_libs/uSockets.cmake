set(REQ_URL "https://gitee.com/wangyunkai1/usockets.git")
set(SHA256 "16eba133dd33eade2f5f8dd87612c04b5dd711066e0471c60d641a2f6a988f16")
set(TAG "v0.8.6_no_submodule")

insight_add_pkg(uSockets
        GIT_TAG ${TAG}
        HEAD_ONLY src
        GIT_REPOSITORY ${REQ_URL}
        SHA256 ${SHA256})

list(APPEND MAIN_INCLUDE ${usockets_INC})

aux_source_directory(${usockets_INC} U_SOCKETS_SRC)
aux_source_directory(${usockets_INC}/crypto U_SOCKETS_SRC)
aux_source_directory(${usockets_INC}/eventing U_SOCKETS_SRC)
aux_source_directory(${usockets_INC}/internal U_SOCKETS_SRC)

