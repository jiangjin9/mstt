use std::{fs, io};
use std::path::Path;

/// 打开文件前进行安全校验
///
/// # 参数
/// * `file_path` - 文件路径
///
/// # 返回值
/// * `Result<(), io::Error>` - 如果校验通过返回 `Ok(())`，否则返回 `Err(io::Error)`
pub fn check_file_safety(file_path: &str) -> io::Result<()> {
    let path = Path::new(file_path);

    // 1. 检查路径是否存在（fs::metadata 和 fs::symlink_metadata 都会检查）
    //    如果不存在，会返回错误，直接传播即可。

    // 2. 检查是否为符号链接（使用 symlink_metadata 避免解析）
    let symlink_metadata = fs::symlink_metadata(path)?;
    if symlink_metadata.file_type().is_symlink() {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "File path points to a symbolic link",
        ));
    }

    // 3. 获取目标文件的实际元数据（因为不是符号链接，所以就是文件本身）
    let metadata = fs::metadata(path)?;

    // 4. 检查文件大小是否超过 1GB
    const MAX_FILE_SIZE: u64 = 1024 * 1024 * 1024; // 1 GiB
    if metadata.len() > MAX_FILE_SIZE {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "File size exceeds 1GB",
        ));
    }

    // 5. 平台特定的权限检查
    //    Unix: 检查其他用户（others）和组（group）是否有写权限是常见的安全关注点。
    //    Windows: 权限模型更复杂（ACL），标准库不直接暴露。通常，如果用户能获取 metadata，
    //             我们不打算在此处做复杂的 ACL 检查，可以跳过或进行简单检查。
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let mode = metadata.permissions().mode();

        // 在 Unix 中，权限位：user(3位) group(3位) others(3位)
        // 我们通常关心 group 和 others 是否有写权限 (w)。
        // 掩码 0o022 表示 group-write 和 others-write 位。
        if mode & 0o022 != 0 {
            return Err(io::Error::new(
                io::ErrorKind::PermissionDenied,
                "File is writable by group or others",
            ));
        }
    }

    // 注意：
    // - **不检查“读权限”**：最准确、最安全的“可读”检查是尝试用 `File::open()` 打开文件。
    //   在此函数中检查读权限既复杂（跨平台）又可能不准确（例如，受父目录权限、ACL、capabilities 影响）。
    //   让调用者在 `File::open()` 时处理 `PermissionDenied` 错误是标准做法。
    // - **Windows 权限**：标准库没有提供简单的方法来检查复杂的 Windows ACL。
    //   如果你的应用有严格的 Windows 安全需求，可能需要调用 Win32 API（例如通过 `winapi` crate），
    //   但这超出了标准库的范围，且增加了复杂性。对于大多数用途，依赖 `File::open()` 的结果是合理的。

    Ok(())
}



/// 安全过滤：防止 CSV 注入（公式注入）
/// 常见恶意前缀：= + @ -
pub fn check_csv_injection(field: &str, row_count: usize, warnings: &mut Vec<String>) -> bool {
    if let Some(first_char) = field.chars().next() {
        if "=+@-".contains(first_char) {
            let e_field = escape_special_chars(field);
            eprintln!("Potential CSV formula injection detected, filtered: {}", &e_field);
            warnings.push(format!("Line {} parse fail: {}", row_count, &e_field));
            // 可选择跳过或转义
            return true;
        }
    }
    false
}

/// 处理字符串中的特殊符号，例如将 \n 替换为 \\n, \t 替换为 \\t 等
///
/// # 参数
/// * `input` - 需要处理的原始字符串
///
/// # 返回值
/// * 处理后的字符串
pub fn escape_special_chars(input: &str) -> String {
    let mut result = input.to_string();

    // 特殊字符及其对应的转义序列
    let special_chars = [
        ("\n", "\\n"),
        ("\t", "\\t"),
        ("\r", "\\r"),
        ("\"", "\\\""),
        ("'", "\\'"),
        ("\x08", "\\b"),  // \b
        ("\x0c", "\\f"),  // \f
        ("\x0b", "\\v"),  // \v
        ("\\", "\\\\"),
    ];

    // 使用 for 循环遍历并替换所有特殊字符
    for (char, escaped_char) in special_chars.iter() {
        result = result.replace(*char, *escaped_char);
    }

    result
}


