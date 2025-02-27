#include "mspti.h"


namespace dynolog_npu {
namespace metric {
class MetricProcessBase
{
public:
    void sendMessage(std::string msg);
    virtual void consumeMsptiData(msptiActivity *record);
    virtual void aggregatedData();
};

void MetricProcessBase::sendMessage(std::string msg)
{
    
}
}
}