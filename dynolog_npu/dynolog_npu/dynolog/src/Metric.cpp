// Copyright (c) Meta Platforms, Inc. and affiliates.
//
// This source code is licensed under the MIT license found in the
// LICENSE file in the root directory of this source tree.

#include "dynolog/src/Metrics.h"

#include <fmt/format.h>
#include <map>

namespace dynolog {

const std::vector<MetricDesc> getAllMetrics() {
  static std::vector<MetricDesc> metrics_ = {
      {.name = "kindName",
       .type = MetricType::Ratio,
       .desc = "Fraction of total CPU time spend on user or system mode."},
      {.name = "duration",
       .type = MetricType::Ratio,
       .desc = "Fraction of total CPU time spent in user mode."},
      {.name = "timestamp",
       .type = MetricType::Ratio,
       .desc = "Fraction of total CPU time spent in system mode."},
      {.name = "deviceId",
       .type = MetricType::Ratio,
       .desc = "Fraction of total CPU time spent in idle mode."},
  };
  return metrics_;
}

// These metrics are dynamic per network drive
const std::vector<MetricDesc> getNetworkMetrics() {
  static std::vector<MetricDesc> metrics_ = {};
  return metrics_;
}

} // namespace dynolog