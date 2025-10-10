/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod tests {
    use path_validator::{FileErrorKind, FileExt};

    #[test]
    fn test_special_path() {
        let result = FileExt::validate("C://*/B/C/D.txt");
        assert_eq!(result, FileErrorKind::InvalidFileName("C://*/B/C/D.txt"));
    }

    #[test]
    fn test_not_exist_path() {
        let result = FileExt::validate("C://A/B/C/D.txt");
        assert_eq!(result, FileErrorKind::NoSuchFile("C://A/B/C/D.txt"));
    }

    #[test]
    fn test_dir_path() {
        let result = FileExt::validate("./src");
        assert_eq!(result, FileErrorKind::DirNotSupported("./src"));
    }

    #[test]
    fn test_double_points_path() {
        let result = FileExt::validate("../../README.md");
        assert_eq!(result, FileErrorKind::InvalidPath("../../README.md"));
    }
}
