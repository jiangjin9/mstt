/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod operator_parser_tests {
    use std::io::Cursor;
    use csv_parser::parser::operator::data_parser::{parse_csv_data, OperatorFromKernelDetail, OperatorFromOpSummary};

    #[test]
    fn test_parse_valid_kernel_detail_csv() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us),aiv_mte3_time(us),Other\nconv2d,MatMul,120.0,20,200,\nrelu,Active,30,3,4,\nmatmul,MatMul,200,20,40,";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromKernelDetail>(cursor).unwrap();
        assert_eq!(result.len(), 3);
        assert_eq!(result[0].name, "conv2d");
        assert_eq!(result[0].duration_us, 120.0);
        assert_eq!(result[0].memory_move_time_us, 220.0);
    }

    #[test]
    fn test_parse_valid_op_summary_csv() {
        let csv_data = "Op Name,OP Type,Task Duration(us),aiv_mte2_time(us),aiv_mte3_time(us),Other\nconv2d,MatMul,120.0,20,200,\nrelu,Active,30,3,4,\nmatmul,MatMul,200,20,40,";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromOpSummary>(cursor).unwrap();
        assert_eq!(result.len(), 3);
        assert_eq!(result[0].name, "conv2d");
        assert_eq!(result[0].duration_us, 120.0);
        assert_eq!(result[0].memory_move_time_us, 220.0);
    }

    #[test]
    fn test_parse_with_duplicate_mte2_column() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us),aiv_mte2_time(us)\nconv2d,MatMul,1,1,0\nrelu,Active,30,3,4";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromKernelDetail>(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "CSV format error: CSV deserialize error: record 1 (line: 2, byte: 59): duplicate field `aiv_mte2_time(us)`");
    }

    #[test]
    fn test_parse_with_missing_mte3_column() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us)\nconv2d,MatMul,1,1\nrelu,Active,30,3";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromKernelDetail>(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "CSV format error: CSV deserialize error: record 1 (line: 2, byte: 41): missing field `aiv_mte3_time(us)`");
    }

    #[test]
    fn test_parse_with_na_duration_column() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)\nconv2d,MatMul,N/A,N/A,N/A\nrelu,Active,1,1,1";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromKernelDetail>(cursor).unwrap();
        assert_eq!(result[0].name, "relu");
    }

    #[test]
    fn test_parse_with_invalid_duration() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)\nconv2d,MatMul,abc,1,0\nrelu,Active,30,3,4";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromKernelDetail>(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "CSV format error: CSV deserialize error: record 1 (line: 2, byte: 59): empty or invalid number");
    }

    #[test]
    fn test_parse_with_blank_duration_kernel_detail_csv() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)\nconv2d,MatMul,1,1,0\nrelu,Active,,3,4";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromKernelDetail>(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "CSV format error: CSV deserialize error: record 2 (line: 3, byte: 79): empty or invalid number");
    }

    #[test]
    fn test_parse_with_blank_type_kernel_detail_csv() {
        let csv_data = "Name,Type,Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)\nconv2d,,1,1,0\nrelu,Active,30,3,4";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromKernelDetail>(cursor).unwrap();
        assert_eq!(result[0].op_type, "Active");
    }

    #[test]
    fn test_parse_with_blank_duration_op_summary_csv() {
        let csv_data = "Op Name,OP Type,Task Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)\nconv2d,MatMul,120.0,20,200\nrelu,Active,,3,4";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromOpSummary>(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "CSV format error: CSV deserialize error: record 2 (line: 3, byte: 97): empty or invalid number");
    }

    #[test]
    fn test_parse_with_blank_name_op_summary_csv() {
        let csv_data = "Op Name,OP Type,Task Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)\n,MatMul,120.0,20,200\nrelu,Active,30,3,4";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromOpSummary>(cursor).unwrap();
        assert_eq!(result[0].name, "relu");
    }

    #[test]
    fn test_csv_injection_filter() {
        let csv_data = "Op Name,OP Type,Task Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)\n=CMD|' /C calc'!A0,A,100,10,20\nsafe_op,Op,50,5,6";
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromOpSummary>(cursor).unwrap();
        assert_eq!(result.len(), 1);
        assert_eq!(result[0].name, "safe_op");
        // 第一行因以 '=' 开头被过滤
    }

    #[test]
    fn test_empty_csv() {
        let csv_data = "Op Name,OP Type,Task Duration(us),aiv_mte2_time(us),aiv_mte3_time(us)"; // 无数据行
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_, OperatorFromOpSummary>(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "File is empty or has invalid data");
    }
}