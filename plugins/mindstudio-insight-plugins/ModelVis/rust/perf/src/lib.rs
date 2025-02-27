use proc_macro::TokenStream;
use quote::{ToTokens, quote};
use syn::{Ident, ItemFn, parse_macro_input, spanned::Spanned};

/// # Add
///
/// `let start_time_ident = std::time::Instant::now()` <br>
/// to the previous line and <br>
/// `println!("{}: {:?}", #stmt_str, start_time_ident.elapsed())` <br>
/// to the next line of the origin code <br>
/// So we can find bottleneck of performance
#[proc_macro_attribute]
pub fn profile_lines(_attr: TokenStream, item: TokenStream) -> TokenStream {
    let item: ItemFn = parse_macro_input!(item);
    let name = &item.sig.ident;
    let params = &item.sig.inputs;
    
    let new_body: Vec<_> = item
        .block
        .stmts
        .iter()
        .flat_map(|stmt| {
            let stmt_str = stmt.to_token_stream().to_string();
            let stmt_clone = stmt.to_token_stream();
            let start_time_ident = Ident::new("start_time", stmt.span());

            vec![
                quote! {
                    let #start_time_ident = std::time::Instant::now();
                },
                stmt_clone,
                quote! {
                    println!("{}: {:?}", #stmt_str, #start_time_ident.elapsed());
                },
            ]
        })
        .collect();

    let expanded = quote! {
        #[inline(never)]
        pub fn #name(#params) {
            #(#new_body)*
        }
    };

    expanded.into()
}
