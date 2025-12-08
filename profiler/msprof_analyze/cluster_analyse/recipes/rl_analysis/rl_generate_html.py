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
import pandas as pd
import plotly.graph_objects as go
import numpy as np


def generate_rl_timeline(
    input_csv="rl_event_summary.csv",
    output_dir=None,
    output_filename="rl_timeline.html",
    title_prefix="RL Timeline",
   
):
    """
    Generate an RL event timeline Gantt chart with interactive Y-axis sorting by Rank ID.
    """
    # ========== Data loading and preprocessing ==========
    short_duration_threshold_ms = 10.0
    max_records_per_chart = 5000
    random_state = 42
    df = pd.read_csv(input_csv)

    df.rename(
        columns={
            "roll": "Roll",
            "domain": "Domain",
            "rank_id": "Rank ID",
            "start_time_ms": "Start",
            "end_time_ms": "Finish",
        },
        inplace=True,
        errors="ignore",
    )

    required = ["Roll", "Domain", "Rank ID", "Start", "Finish"]
    for col in required:
        if col not in df.columns:
            raise ValueError(f"Required column missing: {col}")

    df = df.dropna(subset=required).copy()
    df["Start"] = pd.to_numeric(df["Start"], errors="coerce")
    df["Finish"] = pd.to_numeric(df["Finish"], errors="coerce")
    df["Rank ID"] = pd.to_numeric(df["Rank ID"], errors="coerce").astype("Int64")
    df = df.dropna(subset=["Start", "Finish", "Rank ID"]).copy()
    df = df[df["Finish"] > df["Start"]].copy()
    df["Duration"] = df["Finish"] - df["Start"]

    original_count = len(df)
    t0 = df["Start"].min()
    df["Start"] = df["Start"] - t0
    df["Finish"] = df["Finish"] - t0
    df["Duration"] = df["Finish"] - df["Start"]

    def merge_short_events(group):
        short_mask = group["Duration"] < short_duration_threshold_ms
        short_events = group[short_mask]
        long_events = group[~short_mask]
        if short_events.empty:
            return long_events.copy()
        merged_row = pd.DataFrame(
            [
                {
                    "Start": short_events["Start"].min(),
                    "Finish": short_events["Finish"].max(),
                    "Roll": short_events.iloc[0]["Roll"],
                    "Rank ID": short_events.iloc[0]["Rank ID"],
                    "Domain": short_events.iloc[0]["Domain"],
                    "Duration": short_events["Finish"].max()
                    - short_events["Start"].min(),
                }
            ]
        )
        return pd.concat([long_events.copy(), merged_row], ignore_index=True)

    df_merged = (
        df.groupby(["Roll", "Rank ID", "Domain"], group_keys=False)
        .apply(merge_short_events)
        .reset_index(drop=True)
    )

    if len(df_merged) > max_records_per_chart:
        n_domains = df_merged["Domain"].nunique()
        samples_per_domain = max_records_per_chart // max(1, n_domains)
        df_sampled = (
            df_merged.groupby("Domain", group_keys=False)
            .apply(sample_domain_group)
            .reset_index(drop=True)
        )
        df = df_sampled
    else:
        df = df_merged

    def sample_domain_group(g: pd.DataFrame) -> pd.DataFrame:
        if len(g) <= samples_per_domain:
            return g
        return g.sample(
            n=samples_per_domain,
            random_state=random_state,
        )
    
    # Create Y_Label
    df["Y_Label"] = df["Roll"] + " - Rank " + df["Rank ID"].astype(str)
    unique_y_labels = sorted(df["Y_Label"].unique())

    # Helper to extract Rank ID for sorting
    def extract_rank(label):
        try:
            return int(label.split(" - Rank ")[-1])
        except Exception as e:  
            return float("inf")

    # Two sorting strategies
    y_axis_spacing = max(60, min(100, 800 // max(1, len(unique_y_labels))))
    y_labels_default = sorted(unique_y_labels)
    y_mapping_default = {
        label: i * y_axis_spacing
        for i, label in enumerate(y_labels_default)
    }
    df["Y_default"] = df["Y_Label"].map(y_mapping_default)

    # By Rank ID (then Roll name)
    y_labels_by_rank = sorted(unique_y_labels, key=lambda x: (extract_rank(x), x))
    y_mapping_by_rank = {
        label: i * y_axis_spacing
        for i, label in enumerate(y_labels_by_rank)
    }
    df["Y_by_rank"] = df["Y_Label"].map(y_mapping_by_rank)

    # Plotting setup
    unique_domains = df["Domain"].unique()
    color_palette = [
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
        "#8c564b",
        "#e377c2",
        "#7f7f7f",
        "#bcbd22",
        "#17becf",
    ]
    color_map = {
        dom: color_palette[i % len(color_palette)]
        for i, dom in enumerate(unique_domains)
    }
    bar_height = y_axis_spacing * 0.8

    # Build traces (initially use default Y)
    traces = []
    y_vals_default_list = []
    y_vals_by_rank_list = []

    for domain in unique_domains:
        ddf = df[df["Domain"] == domain].copy()
        y_vals_default = ddf["Y_default"].tolist()
        y_vals_by_rank = ddf["Y_by_rank"].tolist()

        y_vals_default_list.append(y_vals_default)
        y_vals_by_rank_list.append(y_vals_by_rank)

        trace = go.Bar(
            base=ddf["Start"],
            x=ddf["Finish"] - ddf["Start"],
            y=y_vals_default,  # start with default
            orientation="h",
            name=domain,
            marker_color=color_map[domain],
            width=bar_height,
            hovertemplate=(
                "<b>%{data.name}</b><br>"
                + "Start: %{base:.3f} ms<br>"
                + "End: %{customdata[1]:.3f} ms<br>"
                + "Duration: %{x:.3f} ms<br>"
                + "Rank: %{customdata[0]}<extra></extra>"
            ),
            customdata=np.column_stack([ddf["Y_Label"], ddf["Finish"]]),
            showlegend=True,
            textposition="none",
        )
        traces.append(trace)

    fig = go.Figure(data=traces)
    max_time = df["Finish"].max()
    chart_height = max(800, min(len(unique_y_labels) * y_axis_spacing, 3000))

    # Layout
    fig.update_layout(
        title=f"{title_prefix} (Relative Time, Origin = {t0:.3f} ms)",
        xaxis_title="Time (ms, Relative)",
        yaxis_title="Module - Rank",
        xaxis=dict(range=[0, max_time * 1.02], tickformat=".3f", nticks=15),
        yaxis=dict(
            tickmode="array",
            tickvals=list(y_mapping_default.values()),
            ticktext=list(y_mapping_default.keys()),
            autorange="reversed",
        ),
        barmode="overlay",
        height=chart_height,
        hovermode="closest",
        legend_title="Event Type",
        margin=dict(l=180, r=50, t=80, b=50),
        updatemenus=[
            # Hover mode buttons
            dict(
                type="buttons",
                direction="left",
                buttons=[
                    dict(
                        args=[{"hovermode": "closest"}],
                        label="Hover: Current Only",
                        method="relayout",
                    ),
                    dict(
                        args=[{"hovermode": "x unified"}],
                        label="Hover: All Ranks",
                        method="relayout",
                    ),
                ],
                pad={"r": 10, "t": 10},
                showactive=True,
                x=0.7,
                xanchor="left",
                y=1.07,
                yanchor="top",
            ),
            # Sorting buttons
            dict(
                type="buttons",
                direction="left",
                buttons=[
                    dict(
                        args=[
                            {"y": y_vals_default_list},
                            {
                                "yaxis.tickvals": list(y_mapping_default.values()),
                                "yaxis.ticktext": list(y_mapping_default.keys()),
                            },
                        ],
                        label="Sort: Default",
                        method="update",
                    ),
                    dict(
                        args=[
                            {"y": y_vals_by_rank_list},
                            {
                                "yaxis.tickvals": list(y_mapping_by_rank.values()),
                                "yaxis.ticktext": list(y_mapping_by_rank.keys()),
                            },
                        ],
                        label="Sort: By Rank ID",
                        method="update",
                    ),
                ],
                pad={"r": 10, "t": 10},
                showactive=True,
                x=0.85,
                xanchor="left",
                y=1.07,
                yanchor="top",
            ),
        ],
    )

    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, output_filename)

    fig.write_html(
        output_path,
        include_plotlyjs="cdn",
        full_html=True,
        config={
            "displaylogo": False,
            "displayModeBar": True,
            "toImageButtonOptions": {"format": "png", "scale": 2},
        },
    )
    return fig
