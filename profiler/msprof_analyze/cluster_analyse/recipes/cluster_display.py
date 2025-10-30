# Copyright (c) 2024, Huawei Technologies Co., Ltd.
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
import logging

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from IPython.display import display, HTML
from ipywidgets import Dropdown, fixed, interact

logger = logging.getLogger("cluster_display")



def get_stats_cols(df):
    cols = df.columns.tolist()
    q1 = "Q1(Us)" if "Q1(Us)" in cols else "Q1~"
    q3 = "Q3(Us)" if "Q3(Us)" in cols else "Q3~"
    med = "med(Us)" if "med(Us)" in cols else "med~"
    std = "stdev" if "stdev" in cols else "stdev~"
    return q1, q3, med, std


def display_box(df, x=None, **layout_args):
    if x is None:
        x = df.columns[0]
    q1, q3, med, std = get_stats_cols(df)
    fig = go.Figure()
    fig.add_trace(
        go.Box(
            x=df[x],
            q1=df[q1],
            median=df[med],
            q3=df[q3],
            sd=df[std],
            lowerfence=df["minRank"],
            upperfence=df["maxRank"]
        )
    )
    fig.update_layout(**layout_args)
    fig.show()


def display_stats_scatter(df, x=None, **layout_args):
    if x is None:
        x = df.columns[0]
    q1, q3, med, _ = get_stats_cols(df)
    fig = go.Figure()
    col_names = [q1, med, q3, "minRank", "maxRank"]
    for name in col_names:
        fig.add_trace(
            go.Scatter(
                x=df[x],
                y=df[name],
                name=name
            )
        )
    fig.update_layout(**layout_args)
    fig.show()


def display_table_per_rank(df):
    if df.empty:
        display(df)
        return

    rank_groups = df.groupby("rank")

    def display_table(name):
        rank_df = rank_groups.get_group(name)
        rank_df = rank_df.drop(columns=["rank"])
        display(rank_df)

    dropdown = Dropdown(
        options=rank_groups.groups.keys(),
        description="rank:",
        disabled=False,
    )
    interact(
        display_table,
        name=dropdown
    )


def display_stats_per_operation(df, x=None, box=True, scatter=True, table=True, **layout_args):
    if df.empty:
        display(df)
        return

    if x is None:
        x = df.columns[0]

    op_groups = df.groupby(x)

    def display_graphs(name):
        op_df = op_groups.get_group(name)
        if table:
            display(op_df.reset_index(drop=True).set_index("rank"))
        if box:
            display_box(op_df, x=op_df["rank"], **layout_args)
        if scatter:
            display_stats_scatter(op_df, x=op_df["rank"], **layout_args)

    operations = list(op_groups.groups.keys())

    if len(operations) > 1:
        dropdown = Dropdown(
            options=operations,
            description="Operation:",
            disabled=False,
            value=operations[1]
        )
        interact(
            display_graphs,
            name=dropdown
        )
        dropdown.value = operations[0]
    else:
        display_graphs(operations[0])


def display_duration_boxplots(figs, stats_df: pd.DataFrame, orientation="v", title=None,
                              x_title="Names", y_title="Time", legend_title="Legend"):
    mean_ds = stats_df.get("Mean(Us)", None)
    min_ds = stats_df.get("Min(Us)", None)
    max_ds = stats_df.get("Max(Us)", None)
    q1_ds = stats_df.get("Q1(Us)", None)
    median_ds = stats_df.get('Median(Us)', None)
    q3_ds = stats_df.get('Q3(Us)', None)
    display_boxplot(figs, stats_df.index, min_ds, q1_ds, median_ds, q3_ds, max_ds, mean_ds,
                    orientation=orientation, title=title, x_title=x_title, y_title=y_title,
                    legend_title=legend_title)


def display_boxplot(figs, x_axis, min_ds, q1_ds, median_ds, q3_ds, max_ds, mean_ds, orientation="v",
                    title=None, x_title=None, y_title="Time", legend_title="Legend"):
    fig = go.Figure()
    fig.add_trace(
        go.Box(
            x=x_axis,
            lowerfence=min_ds,
            q1=q1_ds,
            median=median_ds,
            q3=q3_ds,
            upperfence=max_ds,
            mean=mean_ds
        )
    )
    fig.update_traces(orientation=orientation)
    fig.update_layout(
        xaxis_title=x_title, yaxis_title=y_title, legend_title=legend_title,
        title=title, height=1024
    )
    fig.show()
    if isinstance(figs, list):
        figs.append(fig)


def display_boxplot(figs, x_axis, min_ds, q1_ds, median_ds, q3_ds, max_ds, mean_ds, category=None,
                    orientation="v", title=None, x_title=None, y_title="Time", legend_title="Legend"):
    fig = go.Figure()

    # 定义颜色方案
    if category is not None:
        # 获取唯一的类别
        unique_categories = list(set(category))
        # 定义颜色列表
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                  '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

        # 为每个类别添加箱线图
        for i, cat in enumerate(unique_categories):
            # 获取当前类别的索引
            cat_indices = [idx for idx, c in enumerate(category) if c == cat]

            # 提取当前类别的数据
            cat_x_axis = [x_axis[idx] for idx in cat_indices] if isinstance(x_axis, list) else x_axis
            cat_min_ds = [min_ds[idx] for idx in cat_indices] if isinstance(min_ds, list) else min_ds
            cat_q1_ds = [q1_ds[idx] for idx in cat_indices] if isinstance(q1_ds, list) else q1_ds
            cat_median_ds = [median_ds[idx] for idx in cat_indices] if isinstance(median_ds, list) else median_ds
            cat_q3_ds = [q3_ds[idx] for idx in cat_indices] if isinstance(q3_ds, list) else q3_ds
            cat_max_ds = [max_ds[idx] for idx in cat_indices] if isinstance(max_ds, list) else max_ds
            cat_mean_ds = [mean_ds[idx] for idx in cat_indices] if isinstance(mean_ds, list) else mean_ds

            # 选择颜色（循环使用颜色列表）
            color = colors[i % len(colors)]

            fig.add_trace(
                go.Box(
                    x=cat_x_axis,
                    lowerfence=cat_min_ds,
                    q1=cat_q1_ds,
                    median=cat_median_ds,
                    q3=cat_q3_ds,
                    upperfence=cat_max_ds,
                    mean=cat_mean_ds,
                    name=str(cat),  # 使用类别名称作为图例标签
                    marker_color=color,
                    line_color=color
                )
            )
    else:
        # 如果没有提供category，使用原来的单一颜色
        fig.add_trace(
            go.Box(
                x=x_axis,
                lowerfence=min_ds,
                q1=q1_ds,
                median=median_ds,
                q3=q3_ds,
                upperfence=max_ds,
                mean=mean_ds
            )
        )

    fig.update_traces(orientation=orientation)
    fig.update_layout(
        xaxis_title=x_title,
        yaxis_title=y_title,
        legend_title=legend_title,
        title=title,
        height=1024
    )
    fig.show()

    if isinstance(figs, list):
        figs.append(fig)

    return fig


def display_graph(figs, x_axis, y_axes, title=None,
                  x_title=None, y_title=None, legend_title="Legend"):
    if isinstance(y_axes, pd.DataFrame):
        data = y_axes.set_index(x_axis)
    elif isinstance(y_axes, dict):
        data = pd.DataFrame(y_axes, index=x_axis)
    elif isinstance(y_axes, pd.Series):
        data = pd.DataFrame({"": y_axes}, index=x_axis)
    elif isinstance(y_axes, np.ndarray):
        data = pd.DataFrame({"": pd.Series(y_axes)}, index=x_axis)
    else:
        return

    fig = data.plot.line()
    fig.update_layout(
        title=title, xaxis_title=x_title, yaxis_title=y_title, legend_title=legend_title
    )
    fig.show()
    if isinstance(figs, list):
        figs.append(fig)


def display_bar(x_axis, y_axes, title=None, y_index=None):
    if isinstance(y_axes, pd.DataFrame):
        data = y_axes.set_index(x_axis)
    elif isinstance(y_axes, dict):
        data = pd.DataFrame(y_axes, index=x_axis)
    elif isinstance(y_axes, pd.Series):
        data = pd.DataFrame({"": y_axes}, index=x_axis)
    elif isinstance(y_axes, np.ndarray):
        data = pd.DataFrame({"": pd.Series(y_axes)}, index=x_axis)
    else:
        return

    fig = data.plot.bar(title=title)
    fig.bar_label(fig.containers[0])
    if y_index is not None and y_index in y_axes:
        # get index of the top1
        top1_indices = data[y_index].nlargest(1).index
        # change the color for the top1
        for i, bar in enumerate(fig.patches):
            if data.index[i] in top1_indices:
                bar.set_color('#FFA500')  # highlight in orange


def display_stats_per_rank_groups_combobox(rank_stats_gdf):
    names = list(rank_stats_gdf.groups.keys())
    if len(names) > 1:
        dropdown = Dropdown(
            options=names, layout={"width": "max-content"}, value=names[1]
        )
        interact(
            __display_stats_per_rank_group,
            selected=dropdown,
            rank_stats_gdf=fixed(rank_stats_gdf)
        )
        dropdown.value = names[0]
    elif len(names) == 1:
        __display_stats_per_rank_group(names[0], rank_stats_gdf)
    else:
        logger.info("cluster_display func:input rank_stats_gdf groups is null so no need to display")


def __display_stats_per_rank_group(selected, rank_stats_gdf):
    df = rank_stats_gdf.get_group(selected)
    df = df.reset_index(drop=True)
    df = df.set_index(df["Rank"])
    display(df)

    figs = []
    display_duration_boxplots(figs, df, x_title="Ranks")
    display_graph(
        figs,
        df.index,
        df[["Q1(Us)", "Median(Us)", "Q3(Us)"]],
        title="50% of Distribution",
        x_title="Ranks"
    )


def display_stats_optional_combobox(options, display_func, args, description="Option:"):
    if len(options) > 1:
        dropdown = Dropdown(
            options=options, layout={"width": "max-content"}, value=options[1],
            description=description
        )
        interact(
            display_func,
            selected=dropdown,
            args=fixed(args)
        )
        dropdown.value = options[0]
    elif len(options) == 1:
        display_func(options[0], args)


COLOR_PALETTE = [
    '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
    '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
    '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5',
    '#c49c94', '#f7b6d2', '#c7c7c7', '#dbdb8d', '#9edae5'
]


def create_legend_color_map(legends):
    """创建 Rank 到颜色的映射"""
    unique_legends = sorted(legends.unique()) if legends is not None else []
    legend_color_map = {}
    for i, rank in enumerate(unique_legends):
        legend_color_map[rank] = COLOR_PALETTE[i % len(COLOR_PALETTE)]

    return legend_color_map, unique_legends


def create_box_trace(name, data_values, name_value, name_prefix, orientation, show_legend, color=None):
    """创建单个箱线图 trace"""
    min_val, q1_val, median_val, q3_val, max_val, mean_val = data_values

    return go.Box(
        x=[name] if orientation == "v" else None,
        y=[name] if orientation == "h" else None,
        lowerfence=[min_val],
        q1=[q1_val],
        median=[median_val],
        q3=[q3_val],
        upperfence=[max_val],
        mean=[mean_val],
        boxpoints=False,
        name=f"{name_prefix} {name_value}",
        showlegend=show_legend,
        marker_color=color,
        line_color=color,
        legendgroup=str(name_value)
    )


def display_duration_boxplots_with_legend(figs, stats_df: pd.DataFrame, legend_column=None, orientation="v", title=None,
                                          x_title="Names", y_title="Time", legend_title="Legend", legend_prefix="",
                                          height=1024):
    # 提取统计数据
    x_axis = stats_df.index
    mean_ds = stats_df.get("Mean(Us)", None)
    min_ds = stats_df.get("Min(Us)", None)
    max_ds = stats_df.get("Max(Us)", None)
    q1_ds = stats_df.get("Q1(Us)", None)
    median_ds = stats_df.get('Median(Us)', None)
    q3_ds = stats_df.get('Q3(Us)', None)

    # 创建颜色映射
    legend_ds = None
    legend_color_map = {}
    if legend_column is not None and legend_column in stats_df.columns:
        legend_ds = stats_df[legend_column]
        legend_color_map, unique_legends = create_legend_color_map(legend_ds, )

    fig = go.Figure()
    added_legend = set()

    # 按原始顺序添加 traces
    for i, name in enumerate(x_axis):
        legend_value = legend_ds.iloc[i] if legend_ds is not None else "N/A"
        color = legend_color_map.get(legend_value, 'gray')

        # 只在第一次遇到该 legend 时显示图例
        show_legend = legend_value not in added_legend
        if show_legend:
            added_legend.add(legend_value)

        # 准备数据值
        data_values = (
            min_ds.iloc[i], q1_ds.iloc[i], median_ds.iloc[i],
            q3_ds.iloc[i], max_ds.iloc[i], mean_ds.iloc[i]
        )

        # 创建并添加 trace
        trace = create_box_trace(
            name=name,
            data_values=data_values,
            name_value=legend_value,
            color=color,
            orientation=orientation,
            show_legend=show_legend,
            name_prefix=legend_prefix
        )
        fig.add_trace(trace)

    # 更新图表布局
    axis_config = {
        'categoryorder': 'array',
        'categoryarray': list(x_axis)
    }

    fig.update_traces(orientation=orientation)
    fig.update_layout(
        xaxis_title=x_title,
        yaxis_title=y_title,
        legend_title=legend_title,
        title=title,
        height=height,
        xaxis=axis_config if orientation == "v" else {},
        yaxis=axis_config if orientation == "h" else {}
    )

    fig.show()

    if isinstance(figs, list):
        figs.append(fig)
