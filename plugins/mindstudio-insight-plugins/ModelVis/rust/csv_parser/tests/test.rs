/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod tests {
    use std::env;
    use csv_parser::{get_filename, is_valid_csv, parse_operator_csv};
    
    #[test]
    fn test_valid_csv() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
    
        let filename = current_dir.join(r#"tests\valid\kernel_details.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        println!("{}", path);
        let name = get_filename(path).unwrap();
        assert_eq!(is_valid_csv(&name), true);
    
        let filename = current_dir.join(r#"tests\valid\op_summary_20250812203130.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        let name = get_filename(path).unwrap();
        assert_eq!(is_valid_csv(&name), true);
    }
    
    #[test]
    fn test_invalid_path() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let filename = current_dir.join(r#"tests\invalid\kernel_details.txt"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        let name = get_filename(path).unwrap();
        assert_eq!(is_valid_csv(&name), false);
    }
    
    #[test]
    fn test_parse_valid_csv() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let filename = current_dir.join(r#"tests\valid\kernel_details.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        match parse_operator_csv(path) {
            Ok(ops) => {
                assert_eq!(ops.len(), 2);
                assert_eq!(ops.get("MatMul").unwrap().avg_duration_us, 120.0);
                assert_eq!(ops.get("MatMul").unwrap().avg_memory_move_time_us, 23.0);
                assert_eq!(ops.get("Active").unwrap().avg_duration_us, 30.0);
                assert_eq!(ops.get("Active").unwrap().avg_memory_move_time_us, 7.0);
            },
            Err(err) => panic!("Error occurred while parsing csv: {}", err),
        }
    }
    
    #[test]
    fn test_parse_invalid_csv() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let filename = current_dir.join(r#"tests\invalid\kernel_details.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        let result = parse_operator_csv(path);
        assert!(result.is_err());
    }
}
