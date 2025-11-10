import argparse
from msprobe.visualization import GraphArgs, build_or_compare_graph


def get_parser_args():
    parser = argparse.ArgumentParser(description="Parse arguments for GraphArgs")
    # -------------------------- 基础必填参数 --------------------------
    parser.add_argument("-np", "--npu_path", dest="npu_path", type=str,
                        help="<Required> The npu path.", required=True)
    parser.add_argument("-o", "--output_path", dest="output_path", type=str,
                        help="<Required> The compare task result out path.", required=True)
    parser.add_argument("-fk", "--framework", dest="framework", type=str,
                        help="<Required> select the framework type, which can be pytorch or mindspore.", required=True)
    # -------------------------- 基础可选参数 --------------------------
    parser.add_argument("-bp", "--bench_path", dest="bench_path", type=str,
                        help="<Required> The bench path.", required=False)
    parser.add_argument("-lm", "--layer_mapping", dest="layer_mapping", type=str, nargs='?', const=True,
                        help="<Optional> The layer mapping file path.", required=False)
    parser.add_argument("-oc", "--overflow_check", dest="overflow_check", action="store_true",
                        help="<Optional> whether open overflow_check for graph.", required=False)
    parser.add_argument("-f", "--fuzzy_match", dest="fuzzy_match", action="store_true",
                        help="<Optional> whether to perform a fuzzy match on the api name.", required=False)
    parser.add_argument("-log", "--is_print_compare_log", dest="is_print_compare_log", action="store_true",
                        help="<Optional> whether print compare log for graph.", required=False)

    # -------------------------- parallel_param_n 参数 --------------------------
    group_n = parser.add_argument_group("Parallel Param N", "Parameters for parallel_param_b")

    group_n.add_argument("-n_rs", "--n_rank_size", type=int)
    group_n.add_argument("-n_tp", "--n_tp", type=int)
    group_n.add_argument("-n_pp", "--n_pp", type=int)
    group_n.add_argument("-n_vpp", "--n_vpp", type=int, default=1)
    group_n.add_argument("-n_or", "--n_order", type=str, default='tp-cp-ep-dp-pp')
    # -------------------------- parallel_param_b 参数 --------------------------
    group_b = parser.add_argument_group("Parallel Param B", "Parameters for parallel_param_b")

    group_b.add_argument("-b_rs", "--b_rank_size", type=int)
    group_b.add_argument("-b_tp", "--b_tp", type=int)
    group_b.add_argument("-b_pp", "--b_pp", type=int)
    group_b.add_argument("-b_vpp", "--b_vpp", type=int, default=1)
    group_b.add_argument("-b_or", "--b_order", type=str, default='tp-cp-ep-dp-pp')

    return parser.parse_args()


if __name__ == "__main__":
    parser_args = get_parser_args()
    graph_args = GraphArgs(
        npu_path=parser_args.npu_path,
        bench_path=parser_args.bench_path,
        output_path=parser_args.output_path,
        is_print_compare_log=parser_args.is_print_compare_log,
        layer_mapping=parser_args.layer_mapping,
        framework=parser_args.framework,
        overflow_check=parser_args.overflow_check,
        fuzzy_match=parser_args.fuzzy_match
    )
    build_or_compare_graph(graph_args)
