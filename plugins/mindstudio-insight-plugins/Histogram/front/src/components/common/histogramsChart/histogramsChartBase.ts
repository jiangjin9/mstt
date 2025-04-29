/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import * as d3 from 'd3';
import { HistogramData } from './computeData';
import { DATA_NUM } from './computeData';
import { notZero } from '@/utils/common';

interface Margin {
    top: number;
    right: number;
    bottom: number;
    left: number;
};
export class HistogramChartBase {
    tooltip: d3.Selection<HTMLDivElement | null, unknown, null, undefined>;
    svg: d3.Selection<HTMLDivElement | null, unknown, null, undefined>;
    gMain: d3.Selection<SVGGElement, unknown, null, undefined>;
    data: HistogramData['histograms'];
    min: number;
    max: number;
    countMax: number;
    margin: Margin;
    chartWidth: number;
    chartHeight: number;
    grap: number;
    xScale: d3.ScaleLinear<number, number, never>;
    color: string;

    constructor(dom: d3.Selection<HTMLDivElement | null, unknown, null, undefined>, data: HistogramData, color: string, margin: Margin) {
        this.margin = margin;
        this.tooltip = dom.select('.tooltip');
        this.svg = dom.select('svg');
        this.svg.select('#maingroup')?.remove();
        this.gMain = this.svg.append('g')
            .attr('id', 'maingroup')
            .attr('transform', `translate(${this.margin.left}, ${this.margin.top})`);
        const { min, max, histograms, countMax } = data;
        this.min = min;
        this.max = max;
        this.countMax = countMax;
        this.data = histograms;
        const width = +this.svg.attr('width');
        const height = +this.svg.attr('height');
        this.chartWidth = width - this.margin.left - this.margin.right;
        this.chartHeight = height - this.margin.top - this.margin.bottom;
        this.grap = this.chartHeight / notZero(histograms.length - 1);
        this.xScale = d3.scaleLinear()
            .domain([min, max])
            .range([0, this.chartWidth]);
        this.color = color;
    };

    init() {
        this.creatAxisX();
    }

    // 创建x轴
    creatAxisX() {
        const xAxis = d3.axisBottom(this.xScale);
        this.gMain.append('g')
            .attr('class', 'axisX')
            .attr('transform', `translate(0, ${this.chartHeight})`)
            .call(xAxis)
            .attr('opacity', 0.3);
    };
};