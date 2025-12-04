# Copyright (c) 2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import tempfile
import unittest
import pandas as pd
import plotly.graph_objects as go
from profiler.msprof_analyze.cluster_analyse.recipes.rl_analysis.rl_generate_html import generate_rl_timeline


class TestGenerateRLTimeline(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.temp_dir.name, "test_rl_event_summary.csv")
        self.output_dir = os.path.join(self.temp_dir.name, "output")
        self.output_file = "test_timeline.html"

        data = {
            "roll": ["Train", "Train", "Infer", "Infer"],
            "domain": ["Actor", "Learner", "Actor", "Actor"],
            "rank_id": [0, 1, 0, 0],
            "start_time_ms": [100.0, 105.0, 200.0, 202.0],
            "end_time_ms": [108.0, 120.0, 205.0, 203.0],
        }
        df = pd.DataFrame(data)
        df.to_csv(self.csv_path, index=False)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_basic_execution(self):
        fig = generate_rl_timeline(
            input_csv=self.csv_path,
            output_dir=self.output_dir,
            output_filename=self.output_file,
            short_duration_threshold_ms=2.0,
            max_records_per_chart=1000,
        )
        self.assertIsNotNone(fig)
        output_path = os.path.join(self.output_dir, self.output_file)
        self.assertTrue(os.path.exists(output_path))

    def test_missing_required_column(self):
        bad_data = pd.DataFrame({
            "roll": ["Train"],
            "domain": ["Actor"],
            "start_time_ms": [100],
            "end_time_ms": [110],
        })
        bad_csv = os.path.join(self.temp_dir.name, "bad.csv")
        bad_data.to_csv(bad_csv, index=False)

        with self.assertRaises(ValueError) as cm:
            generate_rl_timeline(input_csv=bad_csv)
        self.assertIn("Rank ID", str(cm.exception))

    def test_time_normalization(self):
        df = pd.read_csv(self.csv_path)
        min_start = df["start_time_ms"].min()

        fig = generate_rl_timeline(
            input_csv=self.csv_path,
            output_dir=self.output_dir,
            output_filename="test2.html",
        )

        bases = []
        for trace in fig.data:
            bases.extend(trace.base)
        self.assertAlmostEqual(min(bases), 0.0, places=3)
        self.assertIn(f"Origin = {min_start:.3f}", fig.layout.title.text)

    def test_short_event_merge(self):
        data = {
            "roll": ["Train", "Train", "Train"],
            "domain": ["Actor", "Actor", "Actor"],
            "rank_id": [0, 0, 0],
            "start_time_ms": [100.0, 100.5, 101.0],
            "end_time_ms": [100.8, 101.2, 102.0],
        }
        df = pd.DataFrame(data)
        df.to_csv(self.csv_path, index=False)

        fig = generate_rl_timeline(
            input_csv=self.csv_path,
            output_dir=self.output_dir,
            output_filename="merged.html",
            short_duration_threshold_ms=2.0,
            max_records_per_chart=1000,
        )

        merged_count = 0
        for trace in fig.data:
            if trace.name == "Actor":
                merged_count += len(trace.x)
        self.assertEqual(merged_count, 1)

    def test_sampling_when_exceeds_limit(self):
        n = 3000
        data = {
            "roll": ["Train"] * n + ["Infer"] * n,
            "domain": ["Actor"] * n + ["Learner"] * n,
            "rank_id": [0] * n + [1] * n,
            "start_time_ms": list(range(n)) + list(range(n)),
            "end_time_ms": [x + 1 for x in range(n)] + [x + 1 for x in range(n)],
        }
        df = pd.DataFrame(data)
        df.to_csv(self.csv_path, index=False)

        fig = generate_rl_timeline(
            input_csv=self.csv_path,
            output_dir=self.output_dir,
            output_filename="sampled.html",
            max_records_per_chart=100,
        )

        total_traces = sum(len(trace.x) for trace in fig.data)
        self.assertLessEqual(total_traces, 100)

    def test_y_label_and_sorting(self):
        fig = generate_rl_timeline(
            input_csv=self.csv_path,
            output_dir=self.output_dir,
            output_filename="sort.html",
        )

        y_labels = set()
        for trace in fig.data:
            y_labels.update(trace.customdata[:, 0])

        expected_labels = {"Train - Rank 0", "Train - Rank 1", "Infer - Rank 0"}
        self.assertEqual(y_labels, expected_labels)

        ticktext = fig.layout.yaxis.ticktext
        self.assertIn("Infer - Rank 0", ticktext)
        self.assertIn("Train - Rank 0", ticktext)
        self.assertEqual(len(fig.layout.updatemenus), 2)

    def test_empty_dataframe_after_filter(self):
        data = {
            "roll": ["Train"],
            "domain": ["Actor"],
            "rank_id": [0],
            "start_time_ms": [100],
            "end_time_ms": [90],
        }
        df = pd.DataFrame(data)
        df.to_csv(self.csv_path, index=False)

        try:
            fig = generate_rl_timeline(
                input_csv=self.csv_path,
                output_dir=self.output_dir,
                output_filename="empty.html",
            )
            self.assertIsInstance(fig, go.Figure)
        except Exception as e:
            self.fail(f"Unexpected exception: {e}")