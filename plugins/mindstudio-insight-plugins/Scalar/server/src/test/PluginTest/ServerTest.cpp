/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#include "ScalarVisuallyServer.h"
#include "TestUtil.h"
#include <gtest/gtest.h>
class ServerTest : public testing::Test
{
protected:
    void SetUp() override
    {
        std::string currentSourcePath = __FILE__;
        testDataDir =
            currentSourcePath.substr(0, currentSourcePath.find("test"));
        tfeventFilePath =
            testDataDir +
            "/test/test_data/tfevent_data/events.out.tfevents.1728628561";
    }

    void TearDown() override
    {
        ScalarVisuallyServer::Instance().Reset();
    }
    std::string testDataDir;
    std::string tfeventFilePath;
};

TEST_F(ServerTest, ImportDir)
{
    ScalarVisuallyServer::Instance().AddImportedDir(testDataDir);
    EXPECT_TRUE(ScalarVisuallyServer::Instance().IsImportedDir(testDataDir));
}

TEST_F(ServerTest, ImportFile)
{
    auto file = ScalarVisuallyServer::Instance().AddFile(tfeventFilePath);
    EXPECT_NE(file, nullptr);
    EXPECT_TRUE(ScalarVisuallyServer::Instance().IsFileImported(tfeventFilePath));
}

TEST_F(ServerTest, GetFileHierarchy)
{
    ScalarVisuallyServer::Instance().AddImportedDir(testDataDir);
    auto hierarchy = ScalarVisuallyServer::Instance().GetFileHierarchy(tfeventFilePath);
    EXPECT_EQ(hierarchy.size(), 4);
}

TEST_F(ServerTest, FileInfoAddGet)
{
    ScalarVisuallyServer::Instance().AddFile(tfeventFilePath);
    auto fileInfo = ScalarVisuallyServer::Instance().GetFileInfo(tfeventFilePath);
    EXPECT_NE(fileInfo, nullptr);
}

TEST_F(ServerTest, IsFileSupport)
{
    EXPECT_TRUE(ScalarVisuallyServer::IsFileSupported(tfeventFilePath));
}

TEST_F(ServerTest, FileWatch)
{
    ScalarVisuallyServer::Instance().AddFileWatch({testDataDir});
    EXPECT_FALSE(ScalarVisuallyServer::Instance().IsFileWatched(std::string(testDataDir)));
}

TEST_F(ServerTest, VirtualFile)
{
    auto virtualFile = std::make_shared<FileInfo::File>(tfeventFilePath, ParseDataType::TF_EVENT);
    ScalarVisuallyServer::Instance().AddVirtualFile(virtualFile);
    EXPECT_NE(ScalarVisuallyServer::Instance().GetFileInfo(tfeventFilePath), nullptr);
    ScalarVisuallyServer::Instance().DelVirtualFile(virtualFile);
    EXPECT_EQ(ScalarVisuallyServer::Instance().GetFileInfo(tfeventFilePath), nullptr);
}

TEST_F(ServerTest, Cremental)
{
    EXPECT_EQ(ScalarVisuallyServer::Instance().IsIncremental(testDataDir, "test"), true);
    ScalarVisuallyServer::Instance().AddImportedDir(testDataDir);
    ScalarVisuallyServer::Instance().AddIncremental(testDataDir, "test");
    auto incremental = ScalarVisuallyServer::Instance().GetIncremental();
    EXPECT_FALSE(incremental.empty());
    EXPECT_EQ(incremental.begin()->first, "test");
    EXPECT_EQ(incremental.begin()->second.count(testDataDir), 1);
}

TEST_F(ServerTest, OnFileCreate)
{
    ScalarVisuallyServer::Instance().OnFileCreate(std::string(testDataDir), "createFile");
    auto createFile = ScalarVisuallyServer::Instance().GetCreatedFileGroupByDir();
    EXPECT_FALSE(createFile.empty());
    EXPECT_EQ(createFile.begin()->first, testDataDir);
    EXPECT_EQ(createFile.begin()->second.size(), 1);
    EXPECT_EQ(createFile.begin()->second.count("createFile"), 1);
}

TEST_F(ServerTest, OnFileUpdate)
{
    ScalarVisuallyServer::Instance().OnFileDataUpdate(std::string(testDataDir), std::string(tfeventFilePath));

}

TEST_F(ServerTest, AddFile)
{
    std::string filePath = "events.out.tfevents.1728628561";
    ScalarVisuallyServer::Instance().AddFile(filePath);
}

TEST_F(ServerTest, Reset)
{
    std::string filePath = "test_file_path";
    ScalarVisuallyServer::Instance().AddFile(filePath);
    ScalarVisuallyServer::Instance().Reset();
}
