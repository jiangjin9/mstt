# Copyright 2024 Huawei Technologies Co., Ltd
#
# Licensed under the Apache License, Version 2.0 (the License);
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import os
import sys
import argparse
import importlib
import torch.multiprocessing as mp

def load_model(model_name):
    module_name = f"{model_name}"
    try:
        converter = importlib.import_module(module_name)
    except ModuleNotFoundError:
        module_name = model_name
        try:
            converter = importlib.import_module(module_name)
        except ModuleNotFoundError:
            sys.exit(f"Unable to load {model_name}. Exiting.")
    return converter
    


def main():

    parser = argparse.ArgumentParser(description="convert as 2 hf")

    parser.add_argument('-m','--model', type=str, required=True,
                        choices=['llama', 'bloom', 'gptneox'],
                        help='Type of the model')
    parser.add_argument('-i','--input-model-dir', type=str, required=True,
                        help='Directory to load model checkpoint from')
    parser.add_argument('-o','--output-model-dir', type=str, required=True,
                        help='Directory to save model checkpoint to')
    parser.add_argument('-t','--tensor-parallel-size', type=int, required=True)
    parser.add_argument('-p','--pipeline-parallel-size', type=int, required=True)
    parser.add_argument('--model-type', type=str, required=True)
    parser.add_argument("--partition-layers", type=str, help="the partition method of model when pipeline is used")
    args = parser.parse_args()

    converter = load_model(args.model)
    converter.convert(args)

if __name__ == '__main__':
    main()
