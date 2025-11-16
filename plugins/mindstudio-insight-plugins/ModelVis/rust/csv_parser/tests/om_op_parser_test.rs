/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
mod om_op_parser_tests {
    use std::io::Cursor;
    use csv_parser::parser::om_op::data_parser::parse_csv_data;

    #[test]
    fn test_parse_valid_om_op_csv() {
        let csv_data = r#"Index,OpType,NPUDump,DataType,Address,GroundTruth,DataType,TensorIndex,Shape,CosineSimilarity,MaxAbsoluteError,AccumulatedRelativeError,RelativeEuclideanDistance,KullbackLeiblerDivergence,StandardDeviation,MeanAbsoluteError,RootMeanSquareError,MaxRelativeError,MeanRelativeError,CompareFailReason
        0,op1,Conv2D,NaN,NaN,NaN,float32,0,"[1,3,224,224]",0.98,0.001,0.0001,0.0005,0.0002,0.001,0.0005,0.0007,0.001,NaN,NoFailure"#;
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_>(cursor).unwrap();
        assert_eq!(result.len(), 1);
        assert_eq!(result[0].name, "Conv2D");
        assert_eq!(result[0].cosine_similarity, "0.98");
        assert_eq!(result[0].data_type, "float32");
    }

    #[test]
    fn test_parse_with_na_column() {
        let csv_data = r#"Index,OpType,NPUDump,DataType,Address,GroundTruth,DataType,TensorIndex,Shape,CosineSimilarity,MaxAbsoluteError,AccumulatedRelativeError,RelativeEuclideanDistance,KullbackLeiblerDivergence,StandardDeviation,MeanAbsoluteError,RootMeanSquareError,MaxRelativeError,MeanRelativeError,CompareFailReason
        0,op1,relu,float32,NaN,NaN,NaN,0,"[1,3,224,224]",NaN,NaN,NaN,NaN,NaN,NaN,NaN,NaN,NaN,NaN,NoFailure"#;
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_>(cursor).unwrap();
        assert_eq!(result[0].name, "relu");
    }

    #[test]
    fn test_parse_with_blank_type_om_op_csv() {
        let csv_data = r#"Index,OpType,NPUDump,DataType,Address,GroundTruth,DataType,TensorIndex,Shape,CosineSimilarity,MaxAbsoluteError,AccumulatedRelativeError,RelativeEuclideanDistance,KullbackLeiblerDivergence,StandardDeviation,MeanAbsoluteError,RootMeanSquareError,MaxRelativeError,MeanRelativeError,CompareFailReason
        0,,Conv2D,float32,,NaN,NaN,0,"[1,3,224,224]",0.98,0.001,0.0001,0.0005,0.0002,0.001,0.0005,0.0007,0.001,NaN,NoFailure"#;
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_>(cursor);
        assert_eq!(result.unwrap_err().to_string(), "File is empty or has invalid data");
    }

    #[test]
    fn test_csv_injection_filter() {
        let csv_data = r#"Index,OpType,NPUDump,DataType,Address,GroundTruth,DataType,TensorIndex,Shape,CosineSimilarity,MaxAbsoluteError,AccumulatedRelativeError,RelativeEuclideanDistance,KullbackLeiblerDivergence,StandardDeviation,MeanAbsoluteError,RootMeanSquareError,MaxRelativeError,MeanRelativeError,CompareFailReason
        0,op1,=CMD|' /C calc'!A0,float32,NaN,NaN,NaN,0,"[1,3,224,224]",0.98,0.001,0.0001,0.0005,0.0002,0.001,0.0005,0.0007,0.001,NaN,NoFailure
        0,op2,ReLU,float32,NaN,NaN,NaN,1,"[1,64,112,112]",0.99,0.002,0.0002,0.0006,0.0003,0.002,0.0006,0.0008,0.002,0.0009,NoFailure"#;
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_>(cursor).unwrap();
        assert_eq!(result.len(), 1);
        assert_eq!(result[0].name, "ReLU");
        // 第一行因以 '=' 开头被过滤
    }

    #[test]
    fn test_empty_csv() {
        let csv_data = "Index,OpType,NPUDump,DataType,Address,GroundTruth,DataType,TensorIndex,Shape,CosineSimilarity,MaxAbsoluteError,AccumulatedRelativeError,RelativeEuclideanDistance,KullbackLeiblerDivergence,StandardDeviation,MeanAbsoluteError,RootMeanSquareError,MaxRelativeError,MeanRelativeError,CompareFailReason"; // 无数据行
        let cursor = Cursor::new(csv_data);
        let result = parse_csv_data::<_>(cursor);
        assert!(result.is_err());
        assert_eq!(result.unwrap_err().to_string(), "File is empty or has invalid data");
    }
}