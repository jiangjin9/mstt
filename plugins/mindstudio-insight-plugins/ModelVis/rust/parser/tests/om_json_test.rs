/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod om_json_tests {
    use parser::om_json::{parse_om_data, parse_om_json};
    #[test]
    fn test_parse_om_data_simple() {
        let data = parse_om_json("tests/data/om_json_test.json").unwrap();
        assert_eq!(data.name, "reset_output.om_0");
        assert_eq!(data.nodes["input"].name, "input");
        assert_eq!(data.nodes["input"].opType, "Data");
    }

    #[test]
    fn test_parse_om_data_with_something_missing() {
        let data = parse_om_json("tests/data/om_json_test_missing.json").unwrap();
        assert_eq!(data.name, "reset_output.om_0");
        assert_eq!(data.nodes["input"].name, "input");
        assert_eq!(data.nodes["input"].opType, "Data");
        assert_eq!(data.nodes["trans_Cast_0"].input.is_empty(), true);
    }

    #[test]
    #[should_panic]
    fn test_parse_om_data_which_is_wrong() {
        parse_om_data("{name=%view|op_code=call_function\n}").unwrap();
    }
}