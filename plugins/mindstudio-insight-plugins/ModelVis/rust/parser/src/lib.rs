pub mod str_ext;
pub mod processors;
pub mod model;

/// # Export
pub use model::Model;
pub use processors::mind_ir::parse_mindir_model;
pub use str_ext::StrExt;

/// # TODO
/// Migrate from prost generation to handwritten definition because the performance consumption of `String Clone` is too high
/// 
/// # Include
/// prost auto-generated code
pub mod mind_ir {
    include!(concat!(env!("OUT_DIR"), "/mind_ir.rs"));
}
