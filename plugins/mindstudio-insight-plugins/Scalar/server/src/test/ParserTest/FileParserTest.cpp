/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#include <gtest/gtest.h>
#include "TestUtil.h"
#include "ScalarVisuallyServer.h"
#include "parser/ParserFactory.h"
using namespace Insight::Scalar::Parser;
class FileParserTest : public ::testing::Test
{
protected:
    void SetUp() override
    {
        std::string currentSourcePath = __FILE__;
        std::string testDataDir = currentSourcePath.substr(0, currentSourcePath.find("test"));
        tfeventFilePath = testDataDir + "/test/test_data/tfevent_data/events.out.tfevents.1728628561";
        summaryFilePath = testDataDir + "/test/test_data/summary_data/events.out.events.summary.1751337158.0.WIN-AJOM79D92I6_MS";
        mindFormsLogFilePath = testDataDir + "/test/test_data/mindforms/work_0.log";
        ScalarVisuallyServer::Instance().AddFile(tfeventFilePath);
        ScalarVisuallyServer::Instance().AddFile(summaryFilePath);
        ScalarVisuallyServer::Instance().AddFile(mindFormsLogFilePath);
    }
public:
    std::string tfeventFilePath;
    std::string summaryFilePath;
    std::string mindFormsLogFilePath;
};

TEST_F(FileParserTest, tfeventParse)
{
    auto parser = ParserFactory::Instance().CreateFileParse(ParseDataType::TF_EVENT);
    uint64_t offset = 0;
    parser->ParserData(tfeventFilePath, offset);
    EXPECT_EQ(offset, 489958);
}

TEST_F(FileParserTest, summaryParse)
{
    auto parser = ParserFactory::Instance().CreateFileParse(ParseDataType::MINDSPORE_SUMMARY);
    uint64_t offset = 0;
    parser->ParserData(summaryFilePath, offset);
    EXPECT_EQ(offset, 44);
}

TEST_F(FileParserTest, mindformsParse)
{
    auto parser = ParserFactory::Instance().CreateFileParse(ParseDataType::TEXT_LOG);
    uint64_t offset = 0;
    parser->ParserData(mindFormsLogFilePath, offset);
    EXPECT_EQ(offset, 0);
}

TEST_F(FileParserTest, unknowFile)
{
    auto parser = ParserFactory::Instance().CreateFileParse(ParseDataType::Unknown);
    EXPECT_EQ(parser, nullptr);
}

