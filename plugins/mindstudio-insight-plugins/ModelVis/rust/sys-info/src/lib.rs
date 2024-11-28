use std::ffi::CStr;

use ash::{
    Entry,
    vk::{ApplicationInfo, InstanceCreateInfo, make_api_version},
};
use sysinfo::{CpuRefreshKind, MemoryRefreshKind, RefreshKind, System};

pub struct CpuInfo {
    pub name: String,
    pub frequency: u64,
    /// Most modern CPUs use both performance cores and efficiency cores, also known as
    /// P-cores and E-cores, such as Intel Core series, AMD Ryzen series, and Apple Silicon series.
    pub p_core_freq: u64,
    pub e_core_freq: u64,
    pub logical_cores: usize,
    pub physical_cores: usize,
}

pub struct Gpu {
    pub name: String,
    /// ```c
    /// typedef enum VkPhysicalDeviceType {
    ///     VK_PHYSICAL_DEVICE_TYPE_OTHER = 0,
    ///     VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU = 1,
    ///     VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU = 2,
    ///     VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU = 3,
    ///     VK_PHYSICAL_DEVICE_TYPE_CPU = 4,
    /// } VkPhysicalDeviceType;
    /// ```
    /// device type can only be INTEGRATED_GPU、DISCRETE_GPU or VIRTUAL_GPU
    pub device_type: i32,
    pub total_memory: u64,
}

pub struct MemInfo {
    pub total_memory: u64,
    pub available_memory: u64,
    pub used_memory: u64,
    pub total_swap: u64,
    pub used_swap: u64,
}

pub struct SysInfo {
    pub cpu_info: CpuInfo,
    pub gpu_info: Vec<Gpu>,
    pub mem_info: MemInfo,
}

const MB: u64 = 1024 * 1024;

pub fn cpu_info() -> CpuInfo {
    let sys = System::new_with_specifics(RefreshKind::new().with_cpu(CpuRefreshKind::everything()));

    let name = sys.cpus()[0].brand().to_string();
    let frequency = sys.cpus()[0].frequency();
    let logical_cores = sys.cpus().len();
    let physical_cores = sys.physical_core_count().unwrap_or(0);

    /// These cores typically have base frequencies and maximum frequencies,
    /// and during normal operation, they often run closer to the maximum frequency.
    /// The `sysinfo` crate only retrieves the base frequency, so the method of obtaining
    /// the frequency needs to be modified to get a more accurate representation of performance.
    let mut frequencies = sys.cpus().iter().map(|cpu| cpu.frequency()).collect::<Vec<u64>>();
    frequencies.sort_unstable();
    let p_core_freq = *frequencies.last().unwrap_or(&0);
    let e_core_freq = *frequencies.first().unwrap_or(&0);

    CpuInfo { name, frequency, logical_cores, physical_cores, p_core_freq, e_core_freq }
}

pub fn mem_info() -> MemInfo {
    let sys =
        System::new_with_specifics(RefreshKind::new().with_memory(MemoryRefreshKind::everything()));

    let total_memory = sys.total_memory() / MB;
    let available_memory = sys.available_memory() / MB;
    let used_memory = sys.used_memory() / MB;
    let total_swap = sys.total_swap() / MB;
    let used_swap = sys.used_swap() / MB;

    MemInfo { total_memory, available_memory, used_memory, total_swap, used_swap }
}

pub fn gpu_info() -> Vec<Gpu> {
    let entry = unsafe { Entry::load() }.unwrap();
    let app_info =
        ApplicationInfo { api_version: make_api_version(0, 1, 0, 0), ..Default::default() };
    let create_info = InstanceCreateInfo { p_application_info: &app_info, ..Default::default() };
    let instance = unsafe { entry.create_instance(&create_info, None).unwrap() };

    let physical_devices = unsafe { instance.enumerate_physical_devices() }.unwrap();

    let mut gpu_info = Vec::with_capacity(2);

    for physical_device in physical_devices {
        let properties = unsafe { instance.get_physical_device_properties(physical_device) };
        let memory_properties =
            unsafe { instance.get_physical_device_memory_properties(physical_device) };

        /// TODO: use a `buffer` and `String::from_raw_parts`
        let name = unsafe { CStr::from_ptr(properties.device_name.as_ptr()) }
            .to_string_lossy()
            .to_string();
        let total_memory = memory_properties.memory_heaps[0].size / MB;

        let gpu = Gpu { name, device_type: properties.device_type.as_raw(), total_memory };

        gpu_info.push(gpu)
    }

    /// manually drop vulkan instance because ash doesn't impl `Drop` for Instance
    unsafe {
        instance.destroy_instance(None)
    };

    gpu_info
}

/// This function retrieves the current machine's CPU, memory, and GPU information.
/// It runs once when the software starts to determine certain configuration options
/// in order to achieve better performance.
pub fn sys_info() -> SysInfo {
    let cpu_info = cpu_info();
    let mem_info = mem_info();
    let gpu_info = gpu_info();

    SysInfo { cpu_info, mem_info, gpu_info }
}
