#pragma once

#include <string>

#include "include/ExtArgs.hpp"

namespace MindStudioDebugger {

class MindSporeTrigger {
public:
    static void TriggerOnStepBegin(uint32_t device, uint32_t curStep, ExtArgs& args);
    static void TriggerOnStepEnd(ExtArgs& args);
    static void LaunchPreDbg() {}
    static void LaunchPostDbg() {}

private:
    MindSporeTrigger() = default;
    ~MindSporeTrigger() = default;

    static bool stepBeginFlag;
};

}