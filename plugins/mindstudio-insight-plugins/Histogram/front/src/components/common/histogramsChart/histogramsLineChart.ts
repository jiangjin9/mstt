/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { HistogramChartBase } from './histogramsChartBase';
import * as d3 from 'd3';
import { HistogramData } from './computeData';
import { DATA_NUM } from './computeData';

export class HistogramLineChart extends HistogramChartBase {
    yScale: d3.ScaleLinear<number, number, never>;

    constructor(dom: d3.Selection<HTMLDivElement | null, unknown, null, undefined>, data: HistogramData, color: string) {
        super(dom, data, color, { top: 30, right: 60, bottom: 20, left: 10 });
        this.yScale = d3.scaleLinear()
            .domain([0, this.countMax])
            .range([this.chartHeight, 0]);
        this.init();
    };

    init() {
        if (this.data.length < 1) {
            return;
        }
        super.init();
        this.creatAxisY();
        this.drawLine();
        this.mouseMove();
    };

    // 创建y轴
    creatAxisY() {
        const yAxis = d3.axisRight(this.yScale)
            .tickFormat(d => d3.format('.2f')(d));
        this.gMain.append('g')
            .attr('class', 'axisY')
            .attr('transform', `translate(${this.chartWidth}, 0)`)
            .call(yAxis)
            .attr('opacity', 0.3)
            .selectAll('.tick > line')
            .attr('x1', -this.chartWidth);
    };

    // 绘图
    drawLine() {
        this.data.forEach((item, index) => {
            const line = d3.line()
                .x((d: any) => this.xScale(d.x))
                .y((d: any) => this.yScale(d.z));
            const histogram = this.gMain.append('g')
                .attr('class', 'histogram');
            histogram.append('path')
                .attr('class', 'line')
                .attr('index', index)
                .attr('d', line(item.value as any))
                .attr('stroke', this.color)
                .attr('stroke-opacity', 0.5)
                .attr('fill', 'none');
            histogram.append('path')
                .attr('class', 'line')
                .attr('index', index)
                .attr('d', line(item.value as any))
                .attr('stroke', '#ffffff')
                .attr('stroke-width', 5)
                .attr('stroke-opacity', 0)
                .attr('fill', 'none');
            this.hoverAxisY(histogram, index);
        });
        this.hoverAxisX();
    };

    // 鼠标hover
    hoverAxisY(histogram: d3.Selection<SVGGElement, unknown, null, undefined>, index: number) {
        // 为每个面绘制一个点
        histogram.append('circle')
            .attr('class', 'dot')
            .attr('index', index)
            .attr('cx', 0)
            .attr('cy', 0)
            .attr('r', 2)
            .attr('fill', 'none')
            .attr('stroke', 'var(--text-color-primary)')
            .attr('display', 'none');
        histogram.on('mouseenter', () => {
            histogram.select('.dot')
                .attr('fill', 'var(--text-color-primary)');
            histogram.select('.line')
                .attr('stroke', 'var(--text-color-primary)')
                .attr('stroke-opacity', 1);
        }).on('mouseleave', () => {
            histogram.select('.dot')
                .attr('fill', 'none');
            histogram.select('.line')
                .attr('stroke', this.color)
                .attr('stroke-opacity', 0.5);
        });
    };

    hoverAxisX() {
        const hover = this.gMain.append('g')
            .attr('class', 'hover');
        // 绘制坐标轴轴tip
        const hoverAxisX = hover.append('g')
            .attr('class', 'hoverAxisX')
            .attr('display', 'none');
        hoverAxisX.append('line')
            .attr('class', 'hoverAxisXLine')
            .attr('x1', 0)
            .attr('y1', this.chartHeight)
            .attr('x2', 0)
            .attr('y2', this.chartHeight + 6)
            .attr('stroke-width', 1)
            .attr('stroke', 'var(--text-color-primary)');
        hoverAxisX.append('text')
            .attr('class', 'hoverAxisXText')
            .attr('x', 0)
            .attr('y', this.chartHeight + 16)
            .attr('fill', 'var(--text-color-primary)')
            .text('');
        const hoverAxisY = hover.append('g')
            .attr('class', 'hoverAxisY')
            .attr('display', 'none');
        hoverAxisY.append('line')
            .attr('class', 'hoverAxisYLine')
            .attr('x1', this.chartWidth)
            .attr('y1', 0)
            .attr('x2', this.chartWidth + 6)
            .attr('y2', 0)
            .attr('stroke-width', 1)
            .attr('stroke', 'var(--text-color-primary)');
        hoverAxisY.append('text')
            .attr('class', 'hoverAxisYText')
            .attr('x', this.chartWidth + 8)
            .attr('y', 0)
            .attr('fill', 'var(--text-color-primary)')
            .text('');
    };

    // 鼠标移动
    mouseMove() {
        const hover = this.gMain.select('.hover');

        this.svg.on('mousemove', (e) => {
            const mouseSiteX = e.offsetX - this.margin.left;
            const step = this.chartWidth / (DATA_NUM - 1);
            const indexX = Number((mouseSiteX / step).toFixed(0));
            if (indexX > DATA_NUM - 1 || indexX < 0) {
                return;
            }
            const siteX = this.xScale(this.data[0].value[indexX].x);
            const hoverAxisX = hover.select('.hoverAxisX');
            hoverAxisX.select('.hoverAxisXLine')
                .attr('x1', siteX)
                .attr('x2', siteX);
            hoverAxisX.select('.hoverAxisXText')
                .attr('x', siteX)
                .text(this.data[0].value[indexX].x.toFixed(3));
            hoverAxisX.attr('display', '');
            this.gMain.selectAll('.dot')
                .attr('display', '')
                .attr('cx', (_d, index) => this.xScale(this.data[index].value[indexX].x))
                .attr('cy', (_d, index) => this.yScale(this.data[index].value[indexX].z));

            const hoverAxisY = hover.select('.hoverAxisY');
            hoverAxisY.attr('display', 'none');
            if (['line', 'area', 'dot'].includes(e.target.getAttribute('class'))) {
                const index = e.target.getAttribute('index');
                if (index === null) {
                    return;
                }
                const yNum = this.yScale(this.data[index].value[indexX].z);
                hoverAxisY.select('.hoverAxisYLine')
                    .attr('y1', yNum)
                    .attr('y2', yNum);
                hoverAxisY.select('.hoverAxisYText')
                    .attr('y', yNum + 3)
                    .text(this.data[index].value[indexX].z.toFixed(2));
                hoverAxisY.attr('display', '');

                this.tooltip.text(`step ${this.data[index].step}`)
                    .attr('style', `transform: translate(${mouseSiteX}px, ${e.offsetY + 20}px)`);
            } else {
                this.tooltip.attr('style', 'display: none');
            }
        }).on('mouseleave', () => {
            hover.select('.hoverAxisX')
                .attr('display', 'none');
            this.gMain.selectAll('.dot')
                .attr('display', 'none');
            this.tooltip.attr('style', 'display: none');
        });
    };
};
