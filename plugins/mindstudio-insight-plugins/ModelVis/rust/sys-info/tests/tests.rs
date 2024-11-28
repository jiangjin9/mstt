#[cfg(test)]
mod test_sys_info {
    use ash::vk::PhysicalDeviceType;
    use sys_info::{cpu_info, mem_info, sys_info};

    #[test]
    fn test_cpu_info() {
        let cpu_info = cpu_info();

        assert!(!cpu_info.name.is_empty());
        assert!(cpu_info.frequency > 0);
        assert!(cpu_info.p_core_freq >= cpu_info.e_core_freq);
        assert!(cpu_info.logical_cores > 0);
        assert!(cpu_info.physical_cores > 0);
    }

    #[test]
    fn test_mem_info() {
        let mem_info = mem_info();

        assert!(mem_info.total_memory > 0);
        assert!(mem_info.available_memory <= mem_info.total_memory);
        assert!(mem_info.used_memory <= mem_info.total_memory);
        assert!(mem_info.total_swap >= mem_info.used_swap);
    }

    #[test]
    fn test_sys_info() {
        let sys_info = sys_info();

        assert!(!sys_info.cpu_info.name.is_empty());
        assert!(sys_info.cpu_info.frequency > 0);
        assert!(sys_info.cpu_info.p_core_freq >= sys_info.cpu_info.e_core_freq);
        assert!(sys_info.cpu_info.logical_cores > 0);
        assert!(sys_info.cpu_info.physical_cores > 0);

        assert!(sys_info.mem_info.total_memory > 0);
        assert!(sys_info.mem_info.available_memory <= sys_info.mem_info.total_memory);
        assert!(sys_info.mem_info.used_memory <= sys_info.mem_info.total_memory);
        assert!(sys_info.mem_info.total_swap >= sys_info.mem_info.used_swap);

        assert!(!sys_info.gpu_info.is_empty());
        for gpu in &sys_info.gpu_info {
            assert!(!gpu.name.is_empty());
            assert!(
                gpu.device_type == PhysicalDeviceType::INTEGRATED_GPU.as_raw()
                    || gpu.device_type == PhysicalDeviceType::DISCRETE_GPU.as_raw()
                    || gpu.device_type == PhysicalDeviceType::VIRTUAL_GPU.as_raw()
            );
            assert!(gpu.total_memory > 0);
        }
    }
}
