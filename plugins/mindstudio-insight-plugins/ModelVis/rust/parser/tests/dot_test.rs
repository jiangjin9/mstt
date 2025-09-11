/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod dot_tests {
    use parser::dot::record_field::{parse_record_label, record_to_structured};
    #[test]
    fn test_parse_record_label_simple() {
        let parsed = parse_record_label("{name=%view|op_code=call_function\n}").unwrap();
        let records = record_to_structured(&parsed).unwrap();
        println!("{:?}", &records);
        assert_eq!(records.len(), 2);
        assert_eq!(records[0].key, "name");
        assert_eq!(records[0].value, "%view");
        assert_eq!(records[1].key, "op_code");
        assert_eq!(records[1].value, "call_function");
    }

    #[test]
    fn test_parse_record_label_with_nesting() {
        let parsed = parse_record_label("{{Name=a|Age=b}|{Math=c|Physics=d|Chem=e}|Grade=f}").unwrap();
        let records = record_to_structured(&parsed).unwrap();
        println!("{:?}", &records);
        assert_eq!(records.len(), 6);
        assert_eq!(records[3].key, "Physics");
        assert_eq!(records[3].value, "d");
    }
    
    #[test]
    fn test_parse_record_label_with_value_curly_braces() {
        let parsed = parse_record_label("{name=%view|op_code=call_function\\n|target=torch.ops.aten.reshape.default\n|args=([6, 1],)|num_users=1\n|dtype=torch.int64\n|shape=(6, 1)\n|requires_grad=False\n|stride=(1, 1)\n|file=_dynamo/_trace_wrapped_higher_order_op.py:142 return func(*args, **(kwargs or {}))\n}").unwrap();
        let records = record_to_structured(&parsed).unwrap();
        println!("{:?}", &records);
        assert_eq!(records.len(), 10);
        assert_eq!(records[1].key, "op_code");
        assert_eq!(records[1].value, "call_function"); // 尾部的 \n 被自动去除
    }
}


