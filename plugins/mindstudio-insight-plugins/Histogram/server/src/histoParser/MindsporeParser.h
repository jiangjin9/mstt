/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */
#ifndef MINDSPOREPARSER_H
#define MINDSPOREPARSER_H

#include "FileParser.h"
#include "defs/HistoConceptDefs.h"

namespace Insight::Histogram::Parser {
    class MindsporeParser final : public FileParser {
    public:
        MindsporeParser() {
            type_ = ParseDataType::MindSpore_Summary;
        }

        ~MindsporeParser() override = default;

        bool ReadRecord(std::string &eventStr, std::ifstream &input) override;
    private:
        /**
         * @brief check whether contains scalar value
         * @param event MindSpore_Summary event object
         * @return true for success
         */
        bool ParseRecord(std::string &&record) override;
    };
}

#endif //MINDSPOREPARSER_H