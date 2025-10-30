"""
CSVWriter

功能：
- 接收 monitor 返回的 dict {"monitor":name,"rank":rank,"rows":[{...},...]}
- 将 rows 写到 simon output 目录下的 CSV 文件，按 monitor 划分文件
- 默认字段：ts, step, monitor, rank, <other keys...>
- 如果文件不存在，则写入 header
"""

import csv
import os
from typing import Dict, Any, List
from datetime import datetime

class CSVWriter:
    def __init__(self, out_dir: str = "simon_output"):
        self.out_dir = out_dir
        os.makedirs(self.out_dir, exist_ok=True)
        self._known_fields = {}  # monitor_name -> list of fields (header order)

    def _normalize_fieldname(self, k: str) -> str:
        return k

    def write_monitor_data(self, monitor_data: Dict[str, Any]):
        """
        monitor_data: {
            "monitor": str,
            "rank": int,
            "rows": [ {key:val, ...}, ... ]
        }
        """
        monitor_name = monitor_data.get("monitor", "monitor")
        fname = f"monitor_{monitor_name}.csv"
        out_path = os.path.join(self.out_dir, fname)
        rows = monitor_data.get("rows", [])
        if not rows:
            return out_path

        # determine header: union of existing header and keys in rows, maintain order
        existing = self._known_fields.get(monitor_name, None)
        # union fields
        fields = []
        # base fields for prefix
        base = ["ts", "step", "monitor", "rank"]
        # gather row keys
        row_keys = []
        for r in rows:
            for k in r.keys():
                if k not in row_keys:
                    row_keys.append(k)
        # final fields: base + row_keys (excluding duplicates)
        for k in base + row_keys:
            if k not in fields:
                fields.append(k)

        # if we have an existing header, preserve its order and append new fields
        if existing:
            for k in existing:
                if k not in fields:
                    fields.append(k)
            # ensure existing first
            ordered = existing[:]
            for k in fields:
                if k not in ordered:
                    ordered.append(k)
            fields = ordered

        # save known fields
        self._known_fields[monitor_name] = fields

        file_exists = os.path.exists(out_path)
        # write
        with open(out_path, "a", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fields, extrasaction='ignore')
            if not file_exists:
                writer.writeheader()
            for r in rows:
                # ensure base fields
                out_row = {}
                out_row.update(r)
                # fill monitor/rank/ts/step if missing
                if "monitor" not in out_row:
                    out_row["monitor"] = monitor_name
                if "rank" not in out_row:
                    out_row["rank"] = monitor_data.get("rank", "")
                if "ts" not in out_row:
                    out_row["ts"] = datetime.now(datetime.timezone.utc).timestamp()
                if "step" not in out_row:
                    out_row["step"] = r.get("step", "")
                writer.writerow(out_row)

        return out_path
