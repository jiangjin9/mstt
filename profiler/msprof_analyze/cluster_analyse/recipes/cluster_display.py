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


def display_rl_timeline_chart(
        events_df,
        output_path: str = None,
        selected_domains: list = None,
        group_by_communication_rank: str = None,
        show_chart: bool = False,
):
    """
    Display RL timeline chart

    Parameters:
    events_df: Event data DataFrame
    output_path: Output file path, if None then not saved
    selected_domains: List of domains to display, if None then show all (excluding 'default')
    group_by_communication_rank: Communication group to group data by, if None then no grouping
    show_chart: Whether to display the chart (plt.show()), default False
    """
    try:
        import matplotlib.pyplot as plt
        import matplotlib.patches as patches
        from matplotlib.colors import TABLEAU_COLORS
        from tqdm import tqdm
    except ImportError as e:
        logger.error(f"Required libraries not available: {str(e)}")
        return

    if events_df is None or events_df.empty:
        logger.error("No event data available, cannot generate chart")
        return

    # Handle selected domains (exclude 'default' by default)
    if selected_domains is None:
        selected_domains = [domain for domain in events_df['domain'].unique() if domain != 'default']
    else:
        selected_domains = [domain for domain in selected_domains]

    filtered_events_df = events_df[events_df['domain'].isin(selected_domains)].copy()
    if filtered_events_df.empty:
        logger.error("No events found for selected domains")
        return

    # Normalize time
    global_start_time = filtered_events_df['start_time_ms'].min()
    filtered_events_df['normalized_start'] = filtered_events_df['start_time_ms'] - global_start_time

    # Handle grouping by communication domain
    if group_by_communication_rank is not None:
        def extract_group(group_str, prefix):
            group_list = group_str.split(",")
            for group in group_list:
                if group.startswith(prefix):
                    return group
            return None
        filtered_events_df['extracted_group'] = filtered_events_df['communication_group'].apply(
            lambda x: extract_group(x, group_by_communication_rank)
        )
        filtered_events_df = filtered_events_df[filtered_events_df['extracted_group'].notna()]
        if filtered_events_df.empty:
            logger.warning(f"No events found for communication group: {group_by_communication_rank}")
            return
        filtered_events_df['file_key'] = (
            filtered_events_df['roll'].astype(str) + "_" + 
            filtered_events_df['extracted_group'].astype(str)
        )
    else:
        filtered_events_df['file_key'] = (
            filtered_events_df['roll'].astype(str) + ' rank_' + filtered_events_df['rank_id'].astype(str)
        )

    unique_domains = filtered_events_df['domain'].unique()

    # Set font to Times New Roman and domain color
    plt.rcParams['font.family'] = 'Times New Roman'
    plt.rcParams['font.size'] = 12
    tableau_colors = list(TABLEAU_COLORS)
    colors = tableau_colors[:max(len(unique_domains), len(tableau_colors)-1)]
    domain_colors = {}
    for i, domain in enumerate(unique_domains):
        base_color = colors[i % len(colors)]
        domain_colors[domain] = base_color

    # Create a mapping for y-positions with sub-rows for different domains
    file_keys = filtered_events_df['file_key'].unique()

    # For each file_key, determine the domains present and assign sub-rows
    file_key_domains = {}
    for key in file_keys:
        domains_in_key = filtered_events_df[filtered_events_df['file_key'] == key]['domain'].unique()
        file_key_domains[key] = {domain: i for i, domain in enumerate(sorted(domains_in_key))}

    # Create mapping from (file_key, domain) to y-position
    y_mapping = {}
    current_y = 0
    domain_height = 0.2
    file_key_y_positions = {}
    for key in sorted(file_keys):
        domains = file_key_domains[key]
        for domain, sub_row in domains.items():
            y_mapping[(key, domain)] = current_y + sub_row*domain_height
        file_key_y_positions[key] = current_y+len(domains)*domain_height/2
        current_y += len(domains)*domain_height
        current_y += domain_height*0.5

    # Calculate chart height
    fig, ax = plt.subplots(figsize=(16, current_y))

    # Add progress bar for event processing
    for _, event in tqdm(filtered_events_df.iterrows(), total=len(filtered_events_df), desc="Generating timeline"):
        y_pos = y_mapping[(event['file_key'], event['domain'])]
        rect = patches.Rectangle(
            (event['normalized_start'], y_pos),
            event['duration_ms'],
            height=domain_height,
            facecolor=domain_colors[event['domain']]
        )
        ax.add_patch(rect)

    # Add legend
    legend_elements = [patches.Patch(color=color, label=domain) for domain, color in domain_colors.items()]
    ax.legend(handles=legend_elements, loc='center left', bbox_to_anchor=(1, 0.5), fontsize=10)

    # Set axes
    max_time = filtered_events_df['normalized_start'].max() + filtered_events_df['duration_ms'].max()
    ax.set_xlim(0, max_time)
    ax.set_ylim(0, current_y)

    # Set yticks
    ax.set_yticks(list(file_key_y_positions.values()))
    ax.set_yticklabels(list(file_key_y_positions.keys()))

    ax.set_xlabel('Time (milliseconds)', fontsize=12)
    ax.set_title("RL Timeline thumbnail", fontsize=16, fontweight='bold', pad=20)

    plt.tight_layout()

    # Save or display chart
    if output_path:
        plt.savefig(output_path, bbox_inches='tight', dpi=96)
        logger.error(f"Chart saved to {output_path}")

    if show_chart:
        plt.show()
    else:
        plt.close()
