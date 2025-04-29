/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { HistogramChartBase } from './histogramsChartBase';
import * as d3 from 'd3';
import { HistogramData, HistogramDataItem } from './computeData';
import { DATA_NUM } from './computeData';
import { getLightColor } from '@/utils/common';

export class HistogramAreaChart extends HistogramChartBase {
    constructor(dom: d3.Selection<HTMLDivElement | null, unknown, null, undefined>, data: HistogramData, color: string) {
        super(dom, data, color, { top: 110, right: 50, bottom: 20, left: 15 });
        this.init();
    };

    init() {
        if (this.data.length < 1) {
            return;
        }
        super.init();
        this.creatAxisY();
        this.drawLineArea();
        this.mouseMove();
    };

    // 创建y轴
    creatAxisY() {
        const yScale = d3.scaleLinear()
            .domain([0, this.data[this.data.length - 1].step])
            .range([0, this.chartHeight]);
        const yAxis = d3.axisRight(yScale);
        this.gMain.append('g')
            .attr('class', 'axisY')
            .attr('transform', `translate(${this.chartWidth + 10}, 0)`)
            .call(yAxis.ticks(this.data.length < 10 ? this.data.length - 1 : 10))
            .attr('opacity', 0.3);
    };

    // 绘图
    drawLineArea() {
        const colorLevel = 0.02;
        this.data.forEach((item, index) => {
            const stepHeight = index * this.grap;
            const y = (d3.scaleLinear()
                .domain([0, this.countMax])
                .range([stepHeight, stepHeight - 100]));

            const area = d3.area()
                .x((d: any) => this.xScale(d.x))
                .y0(stepHeight)
                .y1((d: any) => y(d.z));
            const histogram = this.gMain.append('g')
                .attr('class', 'histogram');
            histogram.append('path')
                .attr('class', 'area')
                .attr('index', index)
                .attr('d', area(item.value as any))
                .attr('fill', this.color)
                .attr('stroke', 'var(--border-color-tertiary)');
            this.hoverAxisY(histogram, stepHeight, item, y);
            this.color = getLightColor(this.color, colorLevel);
        });
        this.hoverAxisX();
    };

    // 鼠标hover
    hoverAxisY(histogram: d3.Selection<SVGGElement, unknown, null, undefined>,
        stepHeight: number, data: HistogramDataItem, yScale: d3.ScaleLinear<number, number, never>) {
        histogram.append('line')
            .attr('x1', -10)
            .attr('y1', stepHeight)
            .attr('x2', this.chartWidth + 10)
            .attr('y2', stepHeight)
            .attr('stroke-width', 1)
            .attr('stroke', 'var(--text-color-primary)')
            .attr('stroke-opacity', 0.1);

        const topLine = d3.line()
            .x((d: any) => this.xScale(d.x))
            .y((d: any) => yScale(d.z));
        const hover = histogram.append('g')
            .attr('class', 'hover')
            .attr('display', 'none');
        hover.append('path')
            .attr('class', 'topLine')
            .attr('d', topLine([{ z: 0, x: data.value[0].x }, ...data.value, { z: 0, x: data.value[data.value.length - 1].x }] as any))
            .attr('fill', 'none')
            .attr('stroke-width', 1)
            .attr('stroke', 'var(--text-color-primary)');
        hover.append('line')
            .attr('x1', this.chartWidth)
            .attr('y1', stepHeight)
            .attr('x2', this.chartWidth + 15)
            .attr('y2', stepHeight)
            .attr('stroke-width', 1)
            .attr('stroke', 'var(--text-color-primary)');
        hover.append('text')
            .attr('x', this.chartWidth + 18)
            .attr('y', stepHeight)
            .attr('transform', 'translate(0, 4)')
            .attr('font-size', 11)
            .attr('fill', 'var(--text-color-primary)')
            .text(data.step);

        histogram.on('mouseenter', () => {
            histogram.select('.hover')
                .attr('display', '');
            histogram.select('.dot')
                .attr('fill', 'var(--text-color-primary)');
        }).on('mouseleave', () => {
            histogram.select('.hover')
                .attr('display', 'none');
            histogram.select('.dot')
                .attr('fill', function () {
                    return ((this as HTMLElement).parentElement?.firstChild as HTMLElement).getAttribute('fill')
                        || 'var(--text-color-primary)';
                });
        });
    };

    hoverAxisX() {
        const hoverAxisX = this.gMain.append('g')
            .attr('class', 'hoverAxisX');
        // 绘制x轴tip
        hoverAxisX.append('line')
            .attr('x1', 0)
            .attr('y1', this.chartHeight)
            .attr('x2', 0)
            .attr('y2', this.chartHeight + 6)
            .attr('stroke-width', 1)
            .attr('stroke', 'var(--text-color-primary)')
            .attr('display', 'none');
        hoverAxisX.append('text')
            .attr('class', 'hoverAxisXText')
            .attr('x', 0)
            .attr('y', this.chartHeight + 16)
            .attr('fill', 'var(--text-color-primary)')
            .text('')
            .attr('display', 'none');

        // 为每个面绘制一个点
        this.gMain.selectAll('.histogram')
            .append('circle')
            .attr('class', 'dot')
            .attr('index', (_d, i) => (i))
            .attr('cx', 0)
            .attr('cy', 0)
            .attr('r', 2)
            .attr('fill', function () {
                return (this.parentElement?.firstChild as HTMLElement).getAttribute('fill')
                    || 'var(--text-color-primary)';
            })
            .attr('stroke', 'var(--text-color-primary)')
            .attr('display', 'none');
    };

    // 鼠标移动
    mouseMove() {
        const hoverAxisX = this.gMain.select('.hoverAxisX');

        this.svg.on('mousemove', (e) => {
            const mouseSiteX = e.offsetX - this.margin.left;
            const step = this.chartWidth / (DATA_NUM - 1);
            const indexX = Number((mouseSiteX / step).toFixed(0));
            if (indexX > DATA_NUM - 1 || indexX < 0) {
                return;
            }
            const siteX = this.xScale(this.data[0].value[indexX].x);
            hoverAxisX.select('line')
                .attr('display', '')
                .attr('x1', siteX)
                .attr('x2', siteX);
            hoverAxisX.select('.hoverAxisXText')
                .attr('display', '')
                .attr('x', siteX)
                .text(this.data[0].value[indexX].x.toFixed(3));
            this.gMain.selectAll('.dot')
                .attr('display', '')
                .attr('cx', (_d, index) => this.xScale(this.data[index].value[indexX].x))
                .attr('cy', (_d, index) => {
                    const stepHeight = index * this.grap;
                    const y = (d3.scaleLinear()
                        .domain([0, this.countMax])
                        .range([stepHeight, stepHeight - 100]));
                    return y(this.data[index].value[indexX].z);
                });

            if (['area', 'dot', 'topLine'].includes(e.target.getAttribute('class'))) {
                const index = e.target.getAttribute('index');
                if (index === null) {
                    return;
                }
                this.tooltip.text(this.data[index].value[indexX].z.toFixed(2))
                    .attr('style', `transform: translate(${mouseSiteX}px, ${e.offsetY + 20}px)`);
            } else {
                this.tooltip.attr('style', 'display: none');
            }
        }).on('mouseleave', () => {
            hoverAxisX.select('line')
                .attr('display', 'none');
            hoverAxisX.select('.hoverAxisXText')
                .attr('display', 'none');
            this.gMain.selectAll('.dot')
                .attr('display', 'none');
            this.tooltip.attr('style', 'display: none');
        });
    };
};