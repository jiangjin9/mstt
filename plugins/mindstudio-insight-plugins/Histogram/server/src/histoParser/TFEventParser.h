/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef TFEVENTPARSER_H
#define TFEVENTPARSER_H

#include "FileParser.h"
#include "proto/event.pb.h"
#include "defs/HistoConceptDefs.h"

namespace Insight::Histogram::Parser {
class TFEventParser final : public FileParser {
public:
    TFEventParser() {
        type_ = ParseDataType::TF_EVENT;
    }

    ~TFEventParser() override = default;

    bool ReadRecord(std::string &eventStr, std::ifstream &input) override;
private:
    /**
     * @brief check whether contains scalar value
     * @param event tf event object
     * @return true for success
     */
    bool ParseRecord(std::string &&record) override;
};
}

#endif //TFEVENTPARSER_H
