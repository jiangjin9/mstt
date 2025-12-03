
#[cfg(test)]
pub mod command_check_path_tests {
    use std::env;
    use visualization_lib::commands::check_path::check_path;

    #[tokio::test]
    async fn check_success_test() {
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let dot_path = current_dir.join(r#"tests\data\test.dot"#);
        let path = dot_path.to_str().expect("Failed to get current directory");
        let result = check_path(String::from(path)).await;
        assert!(result.is_ok());
    }

    #[tokio::test]
    async fn check_fail_test() {
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let dot_path = current_dir.join(r#"tests\data\unexist\test.dot"#);
        let path = dot_path.to_str().expect("Failed to get current directory");
        let result = check_path(String::from(path)).await;
        assert!(result.is_err());
        assert!(result.unwrap_err().to_string().starts_with("File not found: "));
    }
    
}