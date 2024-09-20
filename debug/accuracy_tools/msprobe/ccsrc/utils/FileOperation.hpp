#include <nlohmann/json.hpp>

#include "include/ErrorCode.hpp"
#include "DataUtils.hpp"

namespace MindStudioDebugger {

constexpr const char* JSON_SUFFIX = ".json";
constexpr const char* NPY_SUFFIX = ".npy";
constexpr const char* CSV_SUFFIX = ".csv";

namespace FileOperation {

DebuggerErrno DumpJson(const std::string &path, const nlohmann::json& content);
DebuggerErrno DumpNpy(const std::string &path, const uint8_t* data, size_t len, DataUtils::DataType dt,
                      const DataUtils::TensorShape& shape);

}
}