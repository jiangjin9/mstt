#pragma once
#include "dynolog/src/Logger.h"

#include "prometheus/exposer.h"
#include "prometheus/registry.h"
#include "prometheus/gauge.h"
#include "prometheus/counter.h"

#include <memory>
#include <mutex>
#include <unordered_map>

DECLARE_int32(prometheus_port);
DECLARE_string(prometheus_path);

namespace dynolog {

struct MarkMetric {
    std::string name;
    std::string sourceKind;
    uint64_t duration;
    uint64_t timestamp;
    uint64_t id1;
    uint64_t id2;
};

class PrometheusManager {
 public:
  struct LoggingGuard {
    std::shared_ptr<PrometheusManager> manager;
    std::lock_guard<std::mutex> lock_guard;
  };

  PrometheusManager();

  void log(const std::string& key, double val) {}

  void log(const struct MarkMetric& metric);

  static LoggingGuard singleton();

 private:
  using GaugeFamily = prometheus::Family<prometheus::Gauge>;
  std::lock_guard<std::mutex> lock() {
    return std::lock_guard(mutex_);
  }

  std::mutex mutex_;
  prometheus::Exposer exposer_;
  std::shared_ptr<prometheus::Registry> registry_;

  std::unordered_map<std::string, prometheus::Gauge*> gauges_;

  std::unordered_map<std::string, GaugeFamily*> dynamic_metrics_;

  friend class PrometheusLoggerTest_ExporterTest_Test;

};

class PrometheusLogger : public Logger {
 public:
  void setTimestamp(Timestamp /*ts*/) override {}
  void logInt(const std::string& key, int64_t val) override {
    logImpl(key, static_cast<uint64_t>(val));
  }

  void logUint(const std::string& key, uint64_t val) override {
    logImpl(key, val);
  }

  void logFloat(const std::string& key, float val) override {
    logImpl(key, static_cast<uint64_t>(val));
  }

  void logStr(const std::string& key, const std::string& val) override {
    logImpl(key, val);
  }

  void finalize() override;

 private:
  void logImpl(const std::string& key, uint64_t val);
  void logImpl(const std::string& key, const std::string& val);
  std::unordered_map<std::string, uint64_t> kvs_;
  std::unordered_map<std::string, std::string> strKvs_;

  friend class PrometheusLoggerTest_BasicTest_Test;
  friend class PrometheusLoggerTest_ExporterTest_Test;
};


} // namespace dynolog
