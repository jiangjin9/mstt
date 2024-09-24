#pragma once

#include <cstdint>

namespace MindStudioDebugger {

class PrecisionDebugger {
public:
    static PrecisionDebugger& GetInstance() {
        static PrecisionDebugger instance_;
        return instance_;
    }

    int32_t Initialize(const std::string& framework, const std::string& cfgFile);
    bool HasInitialized() const {return initialized;}

    void Start();
    void Stop();
    void Step();
    void Step(uint32_t step);

    bool IsEnable() const {return enable;}
    uint32_t GetCurStep() const {return curStep;}

private:
    PrecisionDebugger() = default;
    ~PrecisionDebugger() = default;
    bool initialized{false};
    bool enable{false};
    uint32_t curStep{0};
};

}