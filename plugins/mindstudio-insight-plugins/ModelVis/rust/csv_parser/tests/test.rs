#[cfg(test)]
mod tests {
    use std::env;
    use csv_parser::{is_valid_csv, parse_csv};
    
    #[test]
    fn test_valid_csv() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
    
        let filename = current_dir.join(r#"tests\valid\kernel_detail.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        println!("{}", path);
        assert_eq!(is_valid_csv(path), true);
    
        let filename = current_dir.join(r#"tests\valid\op_summary_20250812203130.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        assert_eq!(is_valid_csv(path), true);
    }
    
    #[test]
    fn test_invalid_path() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let filename = current_dir.join(r#"tests\invalid\kernel_detail.txt"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        assert_eq!(is_valid_csv(path), false);
    }
    
    #[test]
    fn test_parse_valid_csv() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let filename = current_dir.join(r#"tests\invalid\kernel_detail.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        match parse_csv(path) {
            Ok(ops) => {
                assert_eq!(14, ops.len());
            },
            Err(err) => panic!("Error occurred while parsing ONNX model: {}", err),
        }
    }
    
    #[test]
    fn test_parse_invalid_csv() {
        // 获取当前工作目录
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let filename = current_dir.join(r#"tests\invalid\kernel_detail.csv"#);
        let path = filename.to_str().expect("Failed to convert path to string");
        let result = parse_csv(path);
        assert!(result.is_err());
    }
}
