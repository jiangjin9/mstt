import os
import glob
from msprobe.msit.msit.components.llm.msit_llm.compare.torchair_acc_cmp import acc_compare


def graph_compare_parser(parser):
    parser.add_argument("--my-path", dest="my_path", type=str,
                        help="<Required> The graph compare input path.", required=True)
    parser.add_argument("--golden-path", dest="golden_path", type=str,
                        help="<Required> The graph compare gold input path.", required=True)
    parser.add_argument("--output-path", dest="output_path", type=str, default=".",
                        help="<Required> The graph compare input path.", required=False)


def graph_compare_cli(args):
    acc_compare(args.golden_path, args.my_path, args.output_path)
    csv_rename(args.output_path)


def csv_rename(output_path):
    csv_files = glob.glob(os.path.join(output_path, "*.csv"))

    if not csv_files:
        print("csv file not found")     # 需要修改
    else:
        lastest_file = max(csv_files, key=os.path.getmtime)
        new_file_name = lastest_file.replace("msit", "mstt")
        os.rename(lastest_file, new_file_name)
