use proc_macro::TokenStream;
use quote::{ToTokens, quote};
use syn::{Ident, ItemFn, parse_macro_input, spanned::Spanned};

/// # Profile Lines with Memory Tracking
///
/// Adds performance and memory allocation profiling to each statement in a function.
/// Tracks both execution time and heap memory allocations.
#[proc_macro_attribute]
pub fn profile_lines(_attr: TokenStream, item: TokenStream) -> TokenStream {
    let item: ItemFn = parse_macro_input!(item);
    let name = &item.sig.ident;
    let params = &item.sig.inputs;
    let return_type = &item.sig.output;
    let vis = &item.vis;

    let new_body: Vec<_> = item
        .block
        .stmts
        .iter()
        .enumerate()
        .flat_map(|(i, stmt)| {
            let stmt_str = stmt.to_token_stream().to_string();
            let stmt_clone = stmt.to_token_stream();
            let start_time_ident = Ident::new(&format!("start_time_{}", i), stmt.span());
            let start_mem_ident = Ident::new(&format!("start_mem_{}", i), stmt.span());

            let identifier = extract_stmt_identifier(&stmt_str);

            vec![
                quote! {
                    let #start_mem_ident = crate::memory_profiler::get_memory_stats();
                },
                quote! {
                    let #start_time_ident = std::time::Instant::now();
                },
                stmt_clone,
                quote! {
                    let end_mem = crate::memory_profiler::get_memory_stats();
                    let mem_diff = end_mem - #start_mem_ident;
                    let elapsed = #start_time_ident.elapsed();

                    crate::memory_profiler::print_colored_profile(
                        #identifier,
                        elapsed,
                        mem_diff.allocated,
                        mem_diff.deallocated,
                        mem_diff.net_allocated()
                    );
                },
            ]
        })
        .collect();

    let expanded = quote! {
        #[inline(never)]
        #vis fn #name(#params) #return_type {
            #(#new_body)*
        }
    };

    expanded.into()
}

fn extract_stmt_identifier(stmt_str: &str) -> String {
    if let Some(dot_pos) = stmt_str.find('.') {
        if let Some(paren_pos) = stmt_str[dot_pos..].find('(') {
            let method_name = &stmt_str[dot_pos + 1..dot_pos + paren_pos];
            return method_name.trim().to_string();
        }
    }

    if let Some(eq_pos) = stmt_str.find('=') {
        let var_name = stmt_str[..eq_pos].trim();
        if let Some(let_pos) = var_name.find("let ") {
            return var_name[let_pos + 4..].trim().to_string();
        }
        return var_name.to_string();
    }

    stmt_str.chars().take(20).collect::<String>()
}
