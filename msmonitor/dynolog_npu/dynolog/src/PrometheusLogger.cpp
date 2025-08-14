// Copyright (c) Meta Platforms, Inc. and affiliates.
//
// This source code is licensed under the MIT license found in the
// LICENSE file in the root directory of this source tree.

#include "dynolog/src/PrometheusLogger.h"
#include "dynolog/src/Metrics.h"
#include "hbt/src/common/System.h"

#include <fmt/format.h>
#include <glog/logging.h>

#ifdef USE_PROMETHEUS
using namespace prometheus;

DEFINE_int32(
    prometheus_port,
    8080,
    "Port to setup HTTP server for Prometheus to scrape.");

DEFINE_string(
    prometheus_path,
    "metrics",
    "Path to setup HTTP server for Prometheus to scrape."
    );

namespace dynolog {

const std::string DATA_NAME = "mspti_marker_range_const_time";

inline auto& buildGaugeFromMetric(const std::string& name, Registry& registry) {
  return BuildGauge().Name(name).Register(registry);
}

PrometheusManager::PrometheusManager()
    : exposer_(fmt::format("127.0.0.1:{}", FLAGS_prometheus_port)) {
  LOG(INFO) << "Initialized prometheus HTTP server on port = "
            << FLAGS_prometheus_port << ", path = " << FLAGS_prometheus_path;

  // setup registry
  registry_ = std::make_shared<Registry>();

  // setup registry
  exposer_.RegisterCollectable(registry_, "/" + FLAGS_prometheus_path);
}

void PrometheusManager::log(const struct MarkMetric& metric) {
  if (metric.sourceKind == "host") {
    auto& g =
      buildGaugeFromMetric(DATA_NAME, *registry_).Add({{"name", metric.name},
                                                       {"source_kind", "host"},
                                                       {"process_id", std::to_string(metric.id1)},
                                                       {"thread_id", std::to_string(metric.id2)},
                                                       {"timestamp", std::to_string(metric.timestamp)}});
    g.Set(metric.duration);
  } else {
    auto& g =
      buildGaugeFromMetric(DATA_NAME, *registry_).Add({{"name", metric.name},
                                                       {"source_kind", "device"},
                                                       {"device_id", std::to_string(metric.id1)},
                                                       {"stream_id", std::to_string(metric.id2)},
                                                       {"timestamp", std::to_string(metric.timestamp)}});
    g.Set(metric.duration);
  }
  
}

static std::shared_ptr<PrometheusManager> singleton_() {
  static std::shared_ptr<PrometheusManager> manager_ =
      std::make_shared<PrometheusManager>();
  return manager_;
}

// static
PrometheusManager::LoggingGuard PrometheusManager::singleton() {
  auto s = singleton_();
  return LoggingGuard{.manager = s, .lock_guard = s->lock()};
}

void PrometheusLogger::logImpl(const std::string& key, uint64_t val) {
  kvs_[key] = val;
}

void PrometheusLogger::logImpl(const std::string& key, const std::string& val) {
  strKvs_[key] = val;
}

void PrometheusLogger::finalize() {
  auto logging_guard = PrometheusManager::singleton();
  auto prom = logging_guard.manager;
  struct MarkMetric metric;
  metric.name = strKvs_["name"];
  metric.sourceKind = strKvs_["sourceKind"];
  metric.duration = kvs_["duration"];
  metric.timestamp = kvs_["timestamp"];
  metric.id1 = kvs_["id1"];
  metric.id2 = kvs_["id2"];
  prom->log(metric);
}

} // namespace dynolog
#endif // USE_PROMETHEUS
