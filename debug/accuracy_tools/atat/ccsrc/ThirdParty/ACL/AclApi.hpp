#pragma once

extern "C" {

typedef int aclError;
static const int ACL_SUCCESS = 0;
static const int ACL_ERROR_NONE = 0;
static const int ACL_ERROR_REPEAT_INITIALIZE = 100002;

#define ACL_DUMP_MAX_FILE_PATH_LENGTH 4096
typedef struct acldumpChunk  {
    char       fileName[ACL_DUMP_MAX_FILE_PATH_LENGTH];    // 待落盘的Dump数据文件名，ACL_DUMP_MAX_FILE_PATH_LENGTH表示文件名最大长度，当前为4096
    uint32_t   bufLen;                                     // dataBuf数据长度，单位Byte
    uint32_t   isLastChunk;                                // 标识Dump数据是否为最后一个分片，0表示不是最后一个分片，1表示最后一个分片
    int64_t    offset;                                     // Dump数据文件内容的偏移，其中-1表示文件追加内容
    int32_t    flag;                                       // 预留Dump数据标识，当前数据无标识
    uint8_t    dataBuf[0];                                 // Dump数据的内存地址
} acldumpChunk;

__attribute__((weak)) aclError aclInit(const char *configPath);
__attribute__((weak)) aclError aclmdlInitDump();
__attribute__((weak)) aclError aclmdlSetDump(const char *dumpCfgPath);
__attribute__((weak)) aclError aclmdlFinalizeDump();
__attribute__((weak)) aclError acldumpRegCallback(int32_t (* const messageCallback)(const acldumpChunk *, int32_t len), int32_t flag);

}
