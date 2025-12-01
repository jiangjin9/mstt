import csv
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from msprobe.core.common.file_utils import make_dir


class CSVWriter:
    """
    简化版 CSV 写入器，实现基础业务逻辑：
    - 每个 rank 一个目录
    - 每种 monitor 一个 CSV 文件，按行追加
    - 行结构：ts, step, monitor, rank, 以及 rows 里的字段
    """

    def __init__(self, out_dir: str = "simon_output", rank: int = 0, async_write: bool = False):
        self.out_dir = out_dir
        self.rank = rank
        self.async_write = async_write  # 预留，目前只做同步写

        self.rank_dir = os.path.join(self.out_dir, f"rank_{self.rank}")
        make_dir(self.rank_dir)
        self._known_fields: Dict[str, List[str]] = {}

    def write_monitor_data(self, monitor_data: Dict[str, Any]):
        """
        monitor_data: {
            "monitor": str,
            "slug": str,
            "rank": int,
            "step": int,
            "rows": [ {key:val, ...}, ... ]
        }
        """
        rows = monitor_data.get("rows") or []
        if not rows:
            return None

        monitor_name = monitor_data.get("monitor", "monitor")
        slug = monitor_data.get("slug", monitor_name)
        step = monitor_data.get("step", "unknown")
        csv_path = os.path.join(self.rank_dir, f"{slug}.csv")

        # 组装 header
        base_fields = ["ts", "step", "monitor", "rank"]
        row_keys: List[str] = []
        for r in rows:
            for k in r.keys():
                if k not in row_keys and k not in base_fields:
                    row_keys.append(k)
        fields = base_fields + row_keys

        # 如果之前写过该 slug，沿用旧字段顺序，追加新字段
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
                out.setdefault("monitor", monitor_name)
                out.setdefault("rank", monitor_data.get("rank", self.rank))
                out.setdefault("step", step)
                out.setdefault("ts", datetime.now(timezone.utc).timestamp())
                writer.writerow(out)

        return csv_path

    def close(self):
        # 当前无资源需要清理，预留接口
        return None
