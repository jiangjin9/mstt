import csv
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from msprobe.core.common.file_utils import make_dir


class CSVWriterV2:
    """
    Minimal CSV writer for monitor_v2.

    - Each rank gets its own directory: <out_dir>/rank_<rank>/
    - Each monitor writes to <slug>.csv
    - Row structure: step plus dynamic fields from rows (no ts/monitor/rank).
    """

    def __init__(self, out_dir: str = "monitor_v2_output", rank: int = 0, async_write: bool = False):
        self.out_dir = out_dir
        self.rank = rank
        self.async_write = async_write  # reserved, currently synchronous

        self.rank_dir = os.path.join(self.out_dir, f"rank_{self.rank}")
        make_dir(self.rank_dir)
        self._known_fields: Dict[str, List[str]] = {}

    def write_monitor_data(self, monitor_data: Dict[str, Any]):
        rows = monitor_data.get("rows") or []
        if not rows:
            return None

        monitor_name = monitor_data.get("monitor", "monitor")
        slug = monitor_data.get("slug", monitor_name)
        step = monitor_data.get("step", "unknown")
        csv_path = os.path.join(self.rank_dir, f"{slug}.csv")

        base_fields = ["step"]
        row_keys: List[str] = []
        for r in rows:
            for k in r.keys():
                if k not in row_keys and k not in base_fields:
                    row_keys.append(k)
        fields = base_fields + row_keys

        existing = self._known_fields.get(slug)
        if existing:
            for k in fields:
                if k not in existing:
                    existing.append(k)
            fields = existing
        self._known_fields[slug] = fields

        file_exists = os.path.exists(csv_path)
        with open(csv_path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            if not file_exists:
                writer.writeheader()
            for r in rows:
                out = dict(r)
                out.setdefault("step", step)
                writer.writerow(out)

        return csv_path

    def close(self):
        return None
