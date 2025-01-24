import unittest
import sys
import os
import json
import argparse
import struct
import numpy as np
import logging
from transformers import AutoTokenizer
from msprobe.core.common.file_utils import load_json, save_abnormal_txt

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class AnomalyDataProcessor:
    def __init__(self, tokenizer_path, dataset_config_path, anormal_json_path, output_path, single_json_file=False):
        self._check_path_exists(tokenizer_path, "Tokenizer path")
        self._check_path_exists(dataset_config_path, "Dataset config path")
        self._check_path_exists(anormal_json_path, "Anormal JSON path")
        self._check_path_exists(output_path, "Output path")

        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_path)
        self.file_path = dataset_config_path
        self.anormal_json_path = anormal_json_path
        self.output_path = output_path
        self.single_json_file = single_json_file
        
        self.cleaned_content, self.bin_files, self.idx_files = self._parse_dataset_config()

    def _check_path_exists(self, path, path_name):
        if not os.path.exists(path):
            raise ValueError(f"{path_name} {path} does not exist")

    def _parse_dataset_config(self):
        with open(self.file_path, 'r') as file:
            content = file.read().strip().split('\n')
        
        cleaned_content = [line[2:] for line in content]
        bin_files = [f"{path}.bin" for path in cleaned_content]
        idx_files = [f"{path}.idx" for path in cleaned_content]
        
        return cleaned_content, bin_files, idx_files

    def parse_json_files(self):
        result_list = []

        if self.single_json_file:
            json_files = [os.path.basename(self.anormal_json_path)]  
            json_file_path = self.anormal_json_path  
        else:
            json_files = [f for f in os.listdir(self.anormal_json_path) if f.endswith('.json')]
            json_file_path = self.anormal_json_path 
        for json_file in json_files:
            output_data = {}
            json_file_path_to_use = json_file_path if self.single_json_file else os.path.join(json_file_path, json_file)

            try:
                content = load_json(json_file_path_to_use)
            except Exception as e:
                logging.error(f"Failed to read {json_file_path_to_use}: {str(e)}")
                continue

            json_file_name_without_ext = os.path.splitext(json_file)[0]
            output_data['jsonfilename'] = json_file_name_without_ext

            dataset_ids = content.get("dataset_id", [])
            document_ids = content.get("document_ids", [])
            micro_batch_ids = content.get("micro_batch_ids", [])

            cleaned_document_ids = []
            for document in document_ids:
                cleaned_document = []
                for sub_item in document:
                    cleaned_sub_item = [x for x in sub_item if x != -100]
                    cleaned_document.append(cleaned_sub_item)
                cleaned_document_ids.append(cleaned_document)

            filtered_dataset_id = []
            filtered_document_ids = []
            filtered_micro_batch_ids = []

            for index, microbatch in enumerate(micro_batch_ids):
                if microbatch == 1:
                    filtered_micro_batch_ids.append(index + 1)
                    filtered_dataset_id.append(dataset_ids[index])
                    filtered_document_ids.append(cleaned_document_ids[index])

            output_data['dataset_id'] = filtered_dataset_id
            output_data['document_ids'] = filtered_document_ids
            output_data['micro_batch_ids'] = filtered_micro_batch_ids

            result_list.append(json.dumps(output_data, separators=(',', ':')))

        return result_list


    def parse_idx_file(self, idx_path):
        with open(idx_path, 'rb') as stream:
            header = stream.read(9)
            if header != b"MMIDIDX\x00\x00":
                raise ValueError(f"Invalid header in {idx_path}")
            
            version = struct.unpack('<Q', stream.read(8))[0]
            if version != 1:
                raise ValueError(f"Invalid version in {idx_path}")

            dtype_map = {
                1: np.uint8, 2: np.int8, 3: np.int16, 4: np.int32, 5: np.int64, 
                6: np.float64, 7: np.float32, 8: np.uint16
            }
            dtype = dtype_map[struct.unpack('<B', stream.read(1))[0]]

            sequence_count = struct.unpack('<Q', stream.read(8))[0]
            document_count = struct.unpack('<Q', stream.read(8))[0]

            sequence_lengths = np.frombuffer(stream.read(sequence_count * 4), dtype=np.int32)
            sequence_pointers = np.frombuffer(stream.read(sequence_count * 8), dtype=np.int64)
            document_indices = np.frombuffer(stream.read(document_count * 8), dtype=np.int64)

            sequence_modes = np.frombuffer(stream.read(sequence_count), dtype=np.int8) if True else None

        return {
            'dtype': dtype,
            'sequence_count': sequence_count,
            'document_count': document_count,
            'sequence_lengths': sequence_lengths,
            'sequence_pointers': sequence_pointers,
            'document_indices': document_indices,
            'sequence_modes': sequence_modes
        }

    def process_files(self):
        dataset_document_list = self.parse_json_files() 
       
        for dataset_document in dataset_document_list:

            dataset_document_dict = json.loads(dataset_document)
            

            json_file_name = dataset_document_dict.get("jsonfilename", "")
            json_file_name_without_ext = json_file_name
            
            micro_batch_ids = dataset_document_dict.get("micro_batch_ids", [])
            dataset_ids = dataset_document_dict.get("dataset_id", [])
            document_ids = dataset_document_dict.get("document_ids", [])

            for idx,micro_batch_id in enumerate(micro_batch_ids):
                for dataset_idx,dataset_id_values in enumerate(dataset_ids[idx]):
                    for doc_id in document_ids[idx][dataset_idx]:
                        output_dir = os.path.join(self.output_path, json_file_name_without_ext, str(micro_batch_id))
                        os.makedirs(output_dir, exist_ok=True)

                        bin_file_path = self.bin_files[dataset_id_values]
                        idx_file_path = self.idx_files[dataset_id_values]

                        # output_file_name = os.path.join(output_dir, f"{doc_id}_{bin_file_path}.txt")
                        print(f'bin_file_path is {bin_file_path}')
                        output_file_name = os.path.join(output_dir, f"{doc_id}.txt")

                        parse_data = self.parse_idx_file(idx_file_path)

                        start_offset = parse_data['sequence_pointers'][doc_id]
                        end_offset = parse_data['sequence_pointers'][doc_id + 1] if doc_id + 1 < len(parse_data['sequence_pointers']) else None

                        with open(bin_file_path, 'rb') as f:
                            data_content = f.read()
                            selected_data = data_content[start_offset:end_offset] if end_offset else None

                            item_size = 4
                            num_items = len(selected_data) // item_size if selected_data else 0
                            items = [struct.unpack('i', selected_data[i * item_size:(i + 1) * item_size])[0] if selected_data else None for i in range(num_items)]

                            decoded_text = self.tokenizer.decode(items) if items else ""

                            logging.info(f"Writing to {output_file_name}")
                            save_abnormal_txt(output_file_name, decoded_text)
def main():
    parser = argparse.ArgumentParser(description='Process some integers.')
    parser.add_argument("-t", "--tokenizer_path", type=str, required=True, help='Path to the tokenizer')
    parser.add_argument("-d", '--dataset_config_path', type=str, required=True, help='Path to the dataset config file')
    parser.add_argument("-j", '--anormal_json_path', type=str, required=True, help='Path to the anormal json containing JSON files or single json file')
    parser.add_argument("-o", '--output_path', type=str, required=True, help='Output path')
    parser.add_argument("--single_json", action="store_true", help="Process a single JSON file")

    args = parser.parse_args()

    processor = AnomalyDataProcessor(
        tokenizer_path=args.tokenizer_path,
        dataset_config_path=args.dataset_config_path,
        anormal_json_path=args.anormal_json_path,
        output_path=args.output_path,
        single_json_file=args.single_json
    )
    processor.process_files()

if __name__ == "__main__":
    main()
