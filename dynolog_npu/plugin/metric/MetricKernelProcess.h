#include "MetricProcessBase.h"

namespace dynolog_npu {
namespace metric {

class KernelMetric {

public: 
    std::string series();
}

class MetricKernelProcess: MetricProcessBase
{
private:
    /* data */
public:
    override void consumeMsptiData(msptiActivity *record);
    override void aggregatedData();
};
}
}