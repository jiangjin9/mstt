/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod parser_tests {
    use std::io::Cursor;
    use csv_parser::parser::{parse_csv, ValidHeaderField};
    use csv_parser::operator::{Creator, Operator, DURATION_KEY, MTE2_TIME_KEY, NAME_KEY, TYPE_KEY};

    fn get_fields() -> Vec<ValidHeaderField> {
        vec![
            ValidHeaderField { h_field: "op_name".to_string(), h_key: NAME_KEY.to_string() },
            ValidHeaderField { h_field: "op_type".to_string(), h_key: TYPE_KEY.to_string() },
            ValidHeaderField { h_field: "duration".to_string(), h_key: DURATION_KEY.to_string() },
            ValidHeaderField { h_field: "mte2_time".to_string(), h_key: MTE2_TIME_KEY.to_string() },
        ]
    }

    #[test]
    fn test_parse_valid_csv() {
        let csv_data = "op_name,op_type,duration,mte2_time\nconv2d,MatMul,120.0,20\nrelu,Active,30,3\nmatmul,MatMul,200,20";
        let cursor = Cursor::new(csv_data);
        let fields = get_fields();
        let result = parse_csv(cursor, fields, Operator::create_by_row)
            .unwrap();

        assert_eq!(result.rows.len(), 3);
        assert_eq!(result.rows[0].name, "conv2d");
        assert_eq!(result.rows[0].duration_us, 120.0);
        assert_eq!(result.rows[0].mte2_time_us, 20.0);
    }

    #[test]
    fn test_parse_with_invalid_duration() {
        let csv_data = "op_name,op_type,duration,mte2_time\nconv2d,MatMul,abc,1\nrelu,Active,30,3";
        let cursor = Cursor::new(csv_data);
        let fields = get_fields();
        let result = parse_csv(cursor, fields, Operator::create_by_row)
            .unwrap();

        assert_eq!(result.rows.len(), 1); // 只有 relu 被解析
        assert_eq!(result.warnings.len(), 1);
        assert!(result.warnings[0].contains("abc"));
    }

    #[test]
    fn test_csv_injection_filter() {
        let csv_data = "op_name,op_type,duration,mte2_time\n=CMD|' /C calc'!A0,A,100,10\nsafe_op,Op,50,5";
        let cursor = Cursor::new(csv_data);
        let fields = get_fields();
        let result = parse_csv(cursor, fields, Operator::create_by_row)
            .unwrap();

        assert_eq!(result.rows.len(), 1);
        assert_eq!(result.rows[0].name, "safe_op");
        // 第一行因以 '=' 开头被过滤
    }

    #[test]
    fn test_empty_csv() {
        let csv_data = "op_name,op_type,duration,mte2_time"; // 无数据行
        let cursor = Cursor::new(csv_data);
        let fields = get_fields();
        let result = parse_csv(cursor, fields, Operator::create_by_row);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "文件为空或无有效数据");
    }
}