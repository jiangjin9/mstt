use std::{error::Error, io, num, result, str};

mod text;
pub use text::*;

#[derive(Debug, thiserror::Error)]
pub enum ParseError {
    #[error("Syntax error: {detail}")]
    Syntax { line: u32, column: u32, detail: String },

    #[error("String is too short")]
    StringTooShort { line: u32, column: u32 },

    #[error("String is not in quotes")]
    StringNotInQuotes { line: u32, column: u32 },

    #[error("String quotes do not match")]
    StringQuotesUnMatch { line: u32, column: u32 },

    #[error("Could not parse integer: {val}")]
    CouldntParseInt { val: String, line: u32, column: u32 },

    #[error("Could not parse float: {val}")]
    CouldntParseFloat { val: String, line: u32, column: u32 },

    #[error("Couldn't parse enum '{val}'")]
    CouldntParseEnum { val: String, line: u32, column: u32 },

    #[error("IO error: {0}")]
    Io(#[from] io::Error),

    #[error("Bad Unicode")]
    Utf8Error { line: u32, column: u32 },

    #[error("Couldn't parse {expected} '{actual}'")]
    MismatchedType { expected: String, actual: String, line: u32, column: u32 },

    #[error("Unknown field: {tag}")]
    UnknownField { tag: String, line: u32, column: u32 },

    #[error("Unexpected token {token}")]
    UnexpectedToken { token: String, line: u32, column: u32 },

    #[error("Invalid depth")]
    InvalidDepth { line: u32, column: u32 },

    #[error("Unexpected Eof")]
    UnexpectedEof { line: u32, column: u32 },
}

pub type Result<T> = result::Result<T, ParseError>;
