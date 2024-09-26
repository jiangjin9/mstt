#include <fstream>
#include "gtest/gtest.h"
#include "nlohmann/json.hpp"
#include "test_utils.hpp"
#include "base/ErrorInfos.hpp"
#include "base/DebuggerConfig.hpp"

using namespace MindStudioDebugger;

static const std::string cfgContent = R"({
    "task": "statistics",
    "dump_path": "./dump_path", 
    "rank": [],
    "step": [],
    "level": "L1",
    "seed": 1234,
    "is_deterministic": false,
    "enable_dataloader": false,
    "acl_config": "",
    "tensor": {
        "scope": [],
        "list":[],
        "data_mode": ["all"],
        "backward_input": [],
        "file_format": "npy"
    },
    "statistics": {
        "scope": [],
        "list":[],
        "data_mode": ["all"],
        "summary_mode": "statistics"
    },
    "overflow_check": {
        "overflow_nums": 1,
        "check_mode":"all"
    },
    "run_ut": {
        "white_list": [],
        "black_list": [],
        "error_data_path": "./"
    },
    "grad_probe": {
        "grad_level": "L1",
        "param_list": [],
        "bounds": [-1, 0, 1]
    },
    "free_benchmark": {
        "scope": [],
        "list": [],
        "fuzz_device": "npu",
        "pert_mode": "improve_precision",
        "handler_type": "check",
        "fuzz_level": "L1",
        "fuzz_stage": "forward",
        "if_preheat": false,
        "preheat_step": 15,
        "max_sample": 20
    }
})";

class TestConfigPyTorch : public ::testing::Test
{
protected:
    void SetUp(){}
    void TearDown(){}
};

class TestConfigMindSpore : public ::testing::Test
{
protected:
    void SetUp();
    void TearDown(){}
    int32_t DumpCfgFile();
    const std::string framework = "MindSpore";
    const std::string cfgPath = "./config.json";
    nlohmann::json cfgJson;
};

int32_t TestConfigMindSpore::DumpCfgFile()
{
    std::ofstream ofs(cfgPath, std::ios::out | std::ios::trunc);
    if (!ofs.is_open()) {
        return -1;
    }
    try {
        ofs << cfgJson.dump();
    } catch (std::exception &e) {
        ofs.close();
        return -1;
    }

    if (ofs.fail()) {
        return -1;
    }

    return 0;
}

void TestConfigMindSpore::SetUp()
{
    DebuggerConfig::GetInstance().Reset();
    cfgJson = nlohmann::json::parse(cfgContent);
}

TEST_F(TestConfigMindSpore, TestDefaultValue)
{
    DebuggerConfig& cfg = DebuggerConfig::GetInstance();
    EXPECT_FALSE(cfg.IsCfgLoaded());
    EXPECT_EQ(cfg.GetFramework(), DebuggerFramework::FRAMEWORK_PYTORCH);
    EXPECT_TRUE(cfg.GetTaskList().empty());
    EXPECT_EQ(cfg.GetOutputPath(), "./output");
    EXPECT_TRUE(cfg.GetRankRange().empty());
    EXPECT_TRUE(cfg.GetStepRange().empty());
    EXPECT_EQ(cfg.GetDebugLevel(), DebuggerLevel::L1);
    EXPECT_EQ(cfg.GetRandSeed(), 1234);
    EXPECT_FALSE(cfg.IsDeterministic());
    EXPECT_FALSE(cfg.IsDataloaderEnable());
    EXPECT_EQ(cfg.GetFreeBenchmarkCfg(), nullptr);
    EXPECT_EQ(cfg.GetStatisticsCfg(), nullptr);
    EXPECT_EQ(cfg.GetDumpTensorCfg(), nullptr);
    EXPECT_EQ(cfg.GetOverflowCheckCfg(), nullptr);
}

TEST_F(TestConfigMindSpore, TestLoadConfigBase)
{
    int32_t ret;
    DebuggerConfig& cfg = DebuggerConfig::GetInstance();
    ret = cfg.LoadConfig("", cfgPath);
    EXPECT_EQ(ret, -1);
    CLEAN_ERROR_INFO_CACHE();
    ret = cfg.LoadConfig(framework, "./xxx");
    EXPECT_EQ(ret, -1);
    TEST_ExecShellCommand("echo \"invalid content\" > ./invalid.json");
    CLEAN_ERROR_INFO_CACHE();
    ret = cfg.LoadConfig(framework, "./invalid.json");
    EXPECT_EQ(ret, -1);
    TEST_ExecShellCommand("rm ./invalid.json");
    ASSERT_EQ(DumpCfgFile(), 0);
    CLEAN_ERROR_INFO_CACHE();
    ret = cfg.LoadConfig(framework, cfgPath);
    EXPECT_EQ(ret, 0);
    TEST_ExecShellCommand("rm " + cfgPath);
}