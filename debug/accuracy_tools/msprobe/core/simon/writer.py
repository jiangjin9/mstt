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
import threading
from queue import Queue
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from msprobe.core.common.file_utils import make_dir

class CSVWriter:
    def __init__(self, out_dir: str = "simon_output", rank: int = 0, async_write: bool = False):
        self.out_dir = out_dir
        self.rank = rank
        self.rank_dir = os.path.join(self.out_dir, f"rank_{self.rank}")
        make_dir(self.rank_dir)
        self._known_fields = {}  # slug -> list of fields (header order)
        self._async = async_write
        self._queue: Optional[Queue] = Queue() if async_write else None
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        if async_write:
            self._worker = threading.Thread(target=self._run_worker, daemon=True)
            self._worker.start()

    def _normalize_fieldname(self, k: str) -> str:
        return k

    def write_monitor_data(self, monitor_data: Dict[str, Any]):
        """
        monitor_data: {
            "monitor": str,
            "rank": int,
            "step": int,
            "rows": [ {key:val, ...}, ... ]
        }
        """
        if self._async and self._queue is not None:
            self._queue.put(monitor_data)
            return None
        return self._write_monitor_data_sync(monitor_data)

    def _write_monitor_data_sync(self, monitor_data: Dict[str, Any]):
        monitor_name = monitor_data.get("monitor", "monitor")
        slug = monitor_data.get("slug", monitor_name)
        step = monitor_data.get("step", "unknown")
        fname = f"{slug}_step_{step}.csv"
        out_path = os.path.join(self.rank_dir, fname)
        rows = monitor_data.get("rows", [])
        if not rows:
            return out_path

        # determine header: union of existing header and keys in rows, maintain order
        existing = self._known_fields.get(slug, None)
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
        self._known_fields[slug] = fields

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
                    out_row["ts"] = datetime.now(timezone.utc).timestamp()
                if "step" not in out_row:
                    out_row["step"] = r.get("step", "")
                writer.writerow(out_row)

        return out_path

    def _run_worker(self):
        assert self._queue is not None
        while not self._stop_event.is_set() or not self._queue.empty():
            try:
                item = self._queue.get(timeout=0.1)
            except Exception:
                continue
            try:
                self._write_monitor_data_sync(item)
            finally:
                self._queue.task_done()

    def close(self):
        if not self._async:
            return
        self._stop_event.set()
        if self._queue is not None:
            self._queue.join()
        if self._worker is not None:
            self._worker.join(timeout=1)
