/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod parser_tests {
    use std::io::Cursor;
    use csv_parser::parser::{parse_kernel_detail, parse_op_summary};

    #[test]
    fn test_parse_valid_kernel_detail_csv() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us)\nconv2d,MatMul,120.0,20\nrelu,Active,30,3\nmatmul,MatMul,200,20";
        let cursor = Cursor::new(csv_data);
        let result = parse_kernel_detail(cursor)
            .unwrap();

        assert_eq!(result.len(), 3);
        assert_eq!(result[0].name, "conv2d");
        assert_eq!(result[0].duration_us, 120.0);
        assert_eq!(result[0].mte2_time_us, 20.0);
    }

    #[test]
    fn test_parse_valid_op_summary_csv() {
        let csv_data = "Op Name,Op Type,Task Duration(us),aiv_mte2_time(us)\nconv2d,MatMul,120.0,20\nrelu,Active,30,3\nmatmul,MatMul,200,20";
        let cursor = Cursor::new(csv_data);
        let result = parse_op_summary(cursor)
            .unwrap();

        assert_eq!(result.len(), 3);
        assert_eq!(result[0].name, "conv2d");
        assert_eq!(result[0].duration_us, 120.0);
        assert_eq!(result[0].mte2_time_us, 20.0);
    }

    #[test]
    fn test_parse_with_invalid_duration() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us)\nconv2d,MatMul,abc,1\nrelu,Active,30,3";
        let cursor = Cursor::new(csv_data);
        let result = parse_kernel_detail(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "CSV format error: CSV deserialize error: record 1 (line: 2, byte: 41): empty or invalid number");
    }

    #[test]
    fn test_csv_injection_filter() {
        let csv_data = "Op Name,Op Type,Task Duration(us),aiv_mte2_time(us)\n=CMD|' /C calc'!A0,A,100,10\nsafe_op,Op,50,5";
        let cursor = Cursor::new(csv_data);
        let result = parse_op_summary(cursor)
            .unwrap();

        assert_eq!(result.len(), 1);
        assert_eq!(result[0].name, "safe_op");
        // 第一行因以 '=' 开头被过滤
    }

    #[test]
    fn test_empty_csv() {
        let csv_data = "Op Name,Op Type,Task Duration(us),aiv_mte2_time(us)"; // 无数据行
        let cursor = Cursor::new(csv_data);
        let result = parse_op_summary(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "File is empty or has invalid data");
    }
}