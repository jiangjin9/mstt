// bindings.cpp
#include <pybind11/pybind11.h>
#include "ipc_monitor/PyDynamicMonitorProxy.h"

namespace py = pybind11;

PYBIND11_MODULE(IPCMonitor, m) {
   py::class_<torch_npu::profiler::PyDynamicMonitorProxy>(m, "PyDynamicMonitorProxy")
        .def(py::init<>())
        .def("init_dyno", &torch_npu::profiler::PyDynamicMonitorProxy::InitDyno, py::arg("npuId"))
        .def("poll_dyno", &torch_npu::profiler::PyDynamicMonitorProxy::PollDyno);
}