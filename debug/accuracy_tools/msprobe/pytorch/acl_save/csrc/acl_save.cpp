#include <torch/extension.h>
#include <ATen/ATen.h>

#include <cstdio>
#include <cstring>
#include <fstream>
#include <functional>
#include <iostream>
#include <sstream>

// CANN Runtime
#include "acl/acl.h"
#include "acl/acl_rt.h"   // aclrtMemcpy
#include "torch_npu/csrc/core/npu/NPUStream.h"  // c10_npu::getDefaultNPUStream
using Callback = std::function<void(void)>;

namespace {
static int serial_num = 0;
static constexpr const char* kAclRuntimeInitError =
    "ACL runtime not initialized (no current context). Ensure NPU backend is initialized before calling acl_save.";

static void check_acl(aclError err, const char* msg) {
  if (err != ACL_ERROR_NONE) {
    std::ostringstream oss;
    oss << msg << " (aclError=" << static_cast<int>(err) << ")";
    throw std::runtime_error(oss.str());
  }
}

static void ensure_acl_runtime_initialized() {
  aclrtContext ctx = nullptr;
  aclError err = aclrtGetCurrentContext(&ctx);
  if (err != ACL_ERROR_NONE || ctx == nullptr) {
    throw std::runtime_error(kAclRuntimeInitError);
  }
}

static void write_bin_or_throw(const void* src, size_t nbytes, const std::string& path) {
  // 提取文件名并插入序号
  size_t last_slash = path.find_last_of("/\\");
  std::string filename = (last_slash == std::string::npos) ? path : path.substr(last_slash + 1);
  size_t dot_pos = filename.find_last_of('.');
  std::string base = (dot_pos == std::string::npos) ? filename : filename.substr(0, dot_pos);
  std::string ext = (dot_pos == std::string::npos) ? "" : filename.substr(dot_pos);
  std::ostringstream oss_name;
  oss_name << base << "_" << serial_num++ << ext;
  std::string final_path = (last_slash == std::string::npos) ? oss_name.str()
                              : path.substr(0, last_slash + 1) + oss_name.str();

  std::ofstream ofs(final_path, std::ios::out | std::ios::binary | std::ios::trunc);
  if (!ofs.is_open()) {
    std::ostringstream oss;
    oss << "Failed to open file for write: " << final_path;
    throw std::runtime_error(oss.str());
  }
  if (nbytes > 0) {
    ofs.write(reinterpret_cast<const char*>(src), static_cast<std::streamsize>(nbytes));
    if (!ofs.good()) {
      std::ostringstream oss;
      oss << "Failed to write " << nbytes << " bytes to: " << final_path;
      throw std::runtime_error(oss.str());
    }
  }
  ofs.close();
  if (!ofs) {
    std::ostringstream oss;
    oss << "Failed to close file after write: " << final_path;
    throw std::runtime_error(oss.str());
  }
}

void AclrtLaunchCallback(void *user_data) {
  Callback *callback_func = reinterpret_cast<Callback *>(user_data);
  (*callback_func)();
  delete callback_func;
}

static void acl_save_callback(aclrtStream /*stream*/, const at::Tensor& x_dev_c, const std::string& path) {
  at::Tensor xc = x_dev_c.is_contiguous() ? x_dev_c : x_dev_c.contiguous();
  auto out = at::empty_like(
      xc,
      xc.options().device(at::kCPU),
      at::MemoryFormat::Contiguous);
  const size_t nbytes =
      static_cast<size_t>(out.numel()) * static_cast<size_t>(out.element_size());
  if (nbytes == 0) {
    write_bin_or_throw(nullptr, 0, path);
    return;
  }
  aclmdlRICaptureMode mode = ACL_MODEL_RI_CAPTURE_MODE_RELAXED;   
  aclmdlRICaptureThreadExchangeMode(&mode);
  auto memcpy_status = aclrtMemcpy(
      out.data_ptr(),
      nbytes,
      xc.data_ptr(),
      nbytes,
      ACL_MEMCPY_DEVICE_TO_HOST);
  aclmdlRICaptureThreadExchangeMode(&mode);
  if (memcpy_status != ACL_ERROR_NONE) {
    std::cout << "Memcpy failed with error: " << static_cast<int>(memcpy_status) << std::endl;
    return;
  }
  try {
    write_bin_or_throw(out.data_ptr(), nbytes, path);
  } catch (...) {
    std::cout << "Failed to write binary file." << std::endl;
    return;
  }
}

static aclError launch_blocking_callback(aclrtStream stream, aclrtCallback callback, void* user_data) {
  return aclrtLaunchCallback(callback, user_data, ACL_CALLBACK_BLOCK, stream);
}

// 核心复制逻辑：返回 CPU contiguous tensor；source 可在 CPU 或 PrivateUse1(NPU)
static at::Tensor copy_to_cpu(const at::Tensor& x) {
  // 输出在 CPU，contiguous
  auto out = at::empty_like(
      x,
      x.options().device(at::kCPU),
      at::MemoryFormat::Contiguous);

  const size_t nbytes =
      static_cast<size_t>(x.numel()) * static_cast<size_t>(x.element_size());
  if (nbytes == 0) {
    return out;
  }

  const auto dev_type = x.device().type();

  if (dev_type == at::DeviceType::CPU) {
    at::Tensor xc = x.contiguous();
    std::memcpy(out.data_ptr(), xc.const_data_ptr(), nbytes);
    return out;
  }
  // 其他设备兜底：走 PyTorch 自带 to(kCPU)
  return x.to(at::kCPU, /*non_blocking=*/false).contiguous();
}

// =============== 实际算子实现 ===============

// acl_save: 复制到 CPU + 写 bin
static at::Tensor acl_save_impl(const at::Tensor& x, const std::string& path) {
  const auto dev_type = x.device().type();

  if (dev_type != at::DeviceType::PrivateUse1) {
    at::Tensor out = copy_to_cpu(x);
    const size_t nbytes =
        static_cast<size_t>(out.numel()) * static_cast<size_t>(out.element_size());
    write_bin_or_throw(out.const_data_ptr(), nbytes, path);
    return out;
  }

  // PrivateUse1: enqueue callback to pull data via aclrtMemcpy + write
  ensure_acl_runtime_initialized();
  auto stream = c10_npu::getCurrentNPUStream().stream(false);

  auto callback_func = [stream, x, path]() {
    acl_save_callback(stream, x, path);
  };
  auto callback_func_ptr = new Callback(callback_func);
  auto cb_status = launch_blocking_callback(stream, AclrtLaunchCallback, callback_func_ptr);
  if (cb_status != ACL_ERROR_NONE) {
    check_acl(cb_status, "aclrtLaunchCallback failed");
  }
  return x;
}

// =============== Meta（入图） ===============

static at::Tensor acl_save_meta(const at::Tensor& x, const std::string& /*path*/) {
  return at::empty_like(x, x.options().device(at::kMeta));
}

} // namespace

// =============== 注册 schema ===============
TORCH_LIBRARY(my_ns, m) {
  m.def("acl_save(Tensor x, str path) -> Tensor");
}

// =============== 注册后端实现 ===============
TORCH_LIBRARY_IMPL(my_ns, Meta, m) {
  m.impl("acl_save", acl_save_meta);
}

TORCH_LIBRARY_IMPL(my_ns, CPU, m) {
  m.impl("acl_save", acl_save_impl);
}

TORCH_LIBRARY_IMPL(my_ns, PrivateUse1, m) {
  m.impl("acl_save", acl_save_impl);
}

// Python 扩展初始化入口，防 PyInit_* 报错
PYBIND11_MODULE(TORCH_EXTENSION_NAME, m) {
  m.doc() = "aclgraph_ext: NPU->CPU memcpy via aclrtMemcpy (+ optional bin dump), Meta+CPU+NPU";
}
