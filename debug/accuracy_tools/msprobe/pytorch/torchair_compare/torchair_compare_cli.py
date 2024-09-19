from msit_llm.compare.torchair_acc_cmp import acc_compare


def torchair_compare_parser(parser):
    parser.add_argument("--my-path", dest="my_path", type=str,
                        help="<Required> The graph compare input path.", required=True)
    parser.add_argument("--golden-path", dest="golden_path", type=str,
                        help="<Required> The graph compare gold input path.", required=True)
    parser.add_argument("--output-path", dest="output_path", type=str, default=".",
                        help="<Required> The graph compare input path.", required=False)


def torchair_compare_cli(args):
    acc_compare(args.golden_path, args.my_path, args.output_path)
