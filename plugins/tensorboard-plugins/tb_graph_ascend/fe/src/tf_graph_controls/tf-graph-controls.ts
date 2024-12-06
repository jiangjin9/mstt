/* Copyright 2020 The TensorFlow Authors. All Rights Reserved.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
==============================================================================*/

import { customElement, property, observe } from '@polymer/decorators';
import { html, PolymerElement } from '@polymer/polymer';
import * as _ from 'lodash';
import { DarkModeMixin } from '../polymer/dark_mode_mixin';
import '../polymer/irons_and_papers';
import { LegacyElementMixin } from '../polymer/legacy_element_mixin';
import * as tb_debug from '../tb_debug';
import '../tf_dashboard_common/tensorboard-color';
import * as tf_graph_common from '../tf_graph_common/common';
import * as tf_graph_proto from '../tf_graph_common/proto';
import * as tf_graph_render from '../tf_graph_common/render';
import '../tf_graph_common/tf-graph-icon';
import * as tf_graph_util from '../tf_graph_common/util';
import '../tf_graph_node_search/tf-graph-node-search';
import { getRouter } from '../tf_backend/router';
import { fetchPbTxt, parseGraphPbTxt } from '../tf_graph_common/parser';
import '../tf_graph_loader/tf-graph-dashboard-loader';
import * as tf_graph_parser from '../tf_graph_common/parser';
import * as tf_graph_node from '../tf_graph_common/node';
import * as tf_node_info from '../tf_graph_info/tf-node-info';

export interface Selection {
  run: string;
  tag: string | null;
  type: tf_graph_common.SelectionType;
  batch: number;
  step: number;
}
// TODO(stephanwlee): Move this to tf-graph-dashboard
export interface TagItem {
  tag: string | null;
  displayName: string;
  conceptualGraph: boolean;
  opGraph: boolean;
  profile: boolean;
}
// TODO(stephanwlee): Move this to tf-graph-dashboard
export interface RunItem {
  name: string;
  tags: TagItem[];
}
// TODO(stephanwlee): Move this to tf-graph-dashboard
export type Dataset = Array<RunItem>;
@customElement('tf-graph-controls')
class TfGraphControls extends LegacyElementMixin(DarkModeMixin(PolymerElement)) {
  static readonly template = html`
    <style>
      :host {
        color: #555;
        display: flex;
        flex-direction: column;
        font-size: 12px;
        width: 100%;
        --tb-graph-controls-title-color: #000;
        --tb-graph-controls-legend-text-color: #000;
        --tb-graph-controls-text-color: #555;
        --tb-graph-controls-title-font-size: 14px;
        --tb-graph-controls-subtitle-font-size: 14px;
        --paper-input-container-shared-input-style_-_font-size: 14px;
        --paper-font-subhead_-_font-size: 14px;
      }

      :host(.dark-mode) {
        --tb-graph-controls-title-color: #fff;
        --tb-graph-controls-legend-text-color: #f3f3f3;
        --tb-graph-controls-text-color: #eee;
      }

      paper-dropdown-menu {
        --paper-dropdown-menu-input: {
          padding: 0;
          color: gray;
        }
        --iron-icon-width: 15px;
        --iron-icon-height: 15px;
        --primary-text-color: gray;
        --paper-item-min-height: 30px;
      }

      paper-button[raised].keyboard-focus {
        font-weight: normal;
      }

      .run-dropdown {
        --paper-input-container: {
          padding: 5px 0 5px 5px;
        }
      }

      table {
        border-collapse: collapse;
        border-spacing: 0;
      }

      table tr {
        height: 20px;
      }

      table td {
        padding: 0;
        margin: 10px;
      }

      .allcontrols {
        padding: 0 20px 20px;
        flex-grow: 1;
        overflow-y: auto;
      }

      .holder {
        background: var(--secondary-background-color);
        box-sizing: border-box;
        color: var(--tb-graph-controls-text-color);
        width: 100%;
      }

      .legend-toolbar {
        appearance: none;
        background-color: inherit;
        border-top: 1px solid #ccc;
        border-bottom: 1px solid #ccc;
        border-right: none;
        border-left: none;
        cursor: pointer;
        color: var(--tb-graph-controls-legend-text-color);
        font: inherit;
        display: flex;
        align-items: center;
        justify-content: space-between;
        width: 100%;
        outline: none;
      }

      .legend-toolbar,
      .legend-content {
        padding: 8px 20px;
      }

      .toggle-legend-button {
        max-height: 20px;
        max-width: 20px;
        padding: 0;
      }

      .toggle-legend-text {
        font-size: var(--tb-graph-controls-subtitle-font-size);
      }

      paper-radio-button {
        display: block;
        padding: 5px;
      }

      .rectangle {
        width: 40px;
        height: 18px;
        display: inline-block;
        border-radius: 1px;
        margin-right: 10px;
      }

      .-rectangle {
        width: 35px;
        height: 16px;
        background-color: red;
        display: inline-block;
      }

      svg.icon,
      tf-graph-icon {
        width: 60px;
        height: 18px;
      }
      .domainValues {
        margin-bottom: 10px;
        width: 165px;
      }
      .domainStart {
        float: left;
      }
      .domainEnd {
        float: right;
      }
      .colorBox {
        width: 20px;
      }

      .image-icon {
        width: 24px;
        height: 24px;
      }

      .help-icon {
        height: 15px;
        margin: 0;
        padding: 0;
      }

      .gray {
        color: #666;
      }

      .title {
        font-size: var(--tb-graph-controls-title-font-size);
        margin: 8px 5px 8px 0;
        color: var(--tb-graph-controls-title-color);
      }
      .title small {
        font-weight: normal;
      }

      #file {
        padding: 8px 0;
      }

      .color-legend-row {
        align-items: center;
        clear: both;
        display: flex;
        height: 20px;
        margin-top: 5px;
      }

      .color-legend-row .label,
      .color-legend-row svg,
      .color-legend-row tf-graph-icon {
        flex: 0 0 40px;
        margin-right: 20px;
      }

      .control-holder .icon-button {
        font-size: var(--tb-graph-controls-subtitle-font-size);
        margin: 0 -5px;
        padding: 5px;
        display: flex;
        justify-content: flex-start;
        color: var(--tb-graph-controls-text-color);
      }

      .button-text {
        padding-left: 20px;
        text-transform: none;
      }

      .upload-button {
        width: 165px;
        height: 25px;
        text-transform: none;
        margin-top: 4px;
      }

      .button-icon {
        width: 26px;
        height: 26px;
        color: var(--paper-orange-500);
      }

      .hidden-input {
        display: none;
      }

      .allcontrols .control-holder {
        clear: both;
        display: flex;
        justify-content: space-between;
      }

      .allcontrols .control-holder.control-options {
        padding: 0 0 15px 15px;
        flex-direction: column;
      }

      .allcontrols .control-holder paper-toggle-button {
        margin-bottom: 5px;
      }

      span.counter {
        font-size: var(--tb-graph-controls-subtitle-font-size);
        color: gray;
        margin-left: 4px;
      }

      .runs-row .title,
      .tags-row .title {
        display: flex;
        align-items: baseline;
      }

      .runs-row paper-item,
      .tags-row paper-item {
        --paper-item: {
          white-space: nowrap;
        }
      }

      table.control-holder {
        border: 0;
        border-collapse: collapse;
      }

      table.tf-graph-controls td.input-element-table-data {
        padding: 0 0 0 20px;
      }

      .spacer {
        flex-grow: 1;
      }

      .color-text {
        overflow: hidden;
      }

      .color-text.gradient-container {
        margin: 0 5px;
      }

      /** Override inline styles that suppress pointer events for disabled buttons. Otherwise, the */
      /*  tooltips do not appear. */
      paper-radio-group paper-radio-button {
        pointer-events: auto !important;
      }

      .legend-clarifier {
        color: #266236;
        cursor: help;
        display: inline-block;
        text-decoration: underline;
      }

      .legend-clarifier paper-tooltip {
        width: 150px;
      }

      .custom-tooltip {
        font-size: 12px;
      }

      /** Otherwise, polymer UI controls appear atop node search. */
      tf-graph-node-search {
        z-index: 1;
        width: 100%;
      }

      paper-dropdown-menu {
        flex-grow: 1;
      }

      .tabs {
        display: flex;
        border-bottom: 1px solid #ccc;
      }

      .tab-button {
        flex: 1;
        padding: 10px;
        background: #f1f1f1;
        border: none;
        cursor: pointer;
        border-bottom: 3px solid transparent; /* 初始状态下的底部线条透明 */
      }

      .tab-button.active {
        background: #fff;
        border-bottom: 3px solid orange; /* 聚焦时显示橙色线条 */
      }

      .tab-content {
        background: #fffcf3;
        padding-left: 20px;
        flex-grow: 1;
        overflow-y: auto;
      }

      .hidden {
        display: none;
      }

      .toggle-button {
        float: right;
        max-height: 20px;
        max-width: 20px;
        padding: 0;
      }

      .control-toggle-button {
        float: left;
        max-height: 20px;
        max-width: 20px;
        padding: 0;
      }

      details {
        background: #fffcf3;
        margin: 0;
        padding: 0;
      }

      details > details {
        padding-left: 5px;
      }

      details > details > * {
        margin: 0;
      }

      details > details > details {
        padding-left: 10px; /* 每层嵌套增加 5px*/
      }

      summary {
        display: flex;
        align-items: center;
        cursor: pointer;
        background: #fffcf3;
        white-space: nowrap; /* 防止内容换行 */
      }

      .no-arrow::before {
        content: none; // 不显示三角形
      }

      summary::before {
        content: '';
        display: inline-block;
        width: 0;
        height: 0;
        border-left: 4px solid black;
        border-right: 4px solid transparent;
        border-top: 4px solid transparent;
        border-bottom: 4px solid transparent;
        margin-right: 5px;
      }

      details[open] > summary::before {
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 4px solid black;
        border-bottom: 0;
        margin-right: 5px;
      }

      details > details > summary::before {
        border-left: 4px solid black;
        border-right: 4px solid transparent;
        border-top: 4px solid transparent;
        border-bottom: 4px solid transparent;
        margin-right: 5px;
      }

      details > details[open] > summary::before {
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 4px solid black;
        border-bottom: 0;
        margin-right: 5px;
      }

      details > details > details > summary::before {
        border-left: 4px solid black;
        border-right: 4px solid transparent;
        border-top: 4px solid transparent;
        border-bottom: 4px solid transparent;
        margin-right: 5px;
      }

      details > details > details[open] > summary::before {
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 4px solid black;
        border-bottom: 0;
        margin-right: 5px;
      }

      paper-checkbox {
        --paper-checkbox-unchecked-color: gray; /* 选中时的颜色 */
      }
    </style>

    <div class="tabs">
      <button class="tab-button" on-tap="_showNodeControls">设置</button>
      <button class="tab-button" on-tap="_showDirectoryStructure">目录</button>
      <button class="tab-button" on-tap="_showSearchStructure">搜索</button>
      <button class="tab-button" on-tap="_showMatch">匹配</button>
    </div>
    <div id="nodes-content" class="tab-content">
      <div class="allcontrols">
        <div class="control-holder">
          <paper-button class="icon-button" on-tap="_fit" alt="Fit to screen">
            <iron-icon icon="aspect-ratio" class="button-icon"></iron-icon>
            <span class="button-text">Fit to screen</span>
          </paper-button>
        </div>
        <div class="control-holder">
          <paper-button class="icon-button" on-click="download" alt="Download PNG">
            <iron-icon icon="file-download" class="button-icon"></iron-icon>
            <span class="button-text">Download PNG</span>
          </paper-button>
        </div>
        <template is="dom-if" if="[[showUploadButton]]">
          <div class="control-holder">
            <paper-button
              class="icon-button"
              on-click="_getFile"
              alt="Upload file"
              title="Upload a pbtxt file to view a graph from the local filesystem"
            >
              <iron-icon icon="file-upload" class="button-icon"></iron-icon>
              <span class="button-text">Upload file</span>
            </paper-button>

            <div class="hidden-input">
              <input type="file" id="file" name="file" on-change="_updateFileInput" accept=".pbtxt" />
            </div>
          </div>
        </template>
        <div class="control-holder runs-row">
          <div class="title">Run <span class="counter">([[datasets.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
            <paper-listbox class="dropdown-content" selected="{{_selectedRunIndex}}" slot="dropdown-content">
              <template is="dom-repeat" items="[[datasets]]">
                <paper-item>[[item.name]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
        <template is="dom-if" if="[[showSessionRunsDropdown]]">
          <div class="control-holder tags-row">
            <div class="title">
              Tag
              <span class="counter">([[_numTags(datasets, _selectedRunIndex)]])</span>
            </div>
            <paper-dropdown-menu no-label-float no-animations horizontal-align="left" noink class="run-dropdown">
              <paper-listbox class="dropdown-content" selected="{{_selectedTagIndex}}" slot="dropdown-content">
                <template is="dom-repeat" items="[[_getTags(datasets, _selectedRunIndex)]]">
                  <paper-item on-click="_clearMicroStep">[[item.displayName]]</paper-item>
                </template>
              </paper-listbox>
            </paper-dropdown-menu>
          </div>
        </template>
        <div class="control-holder runs-row">
          <template is="dom-if" if="{{steplist.length}}">
            <div class="title">Step <span class="counter">([[steplist.length]])</span></div>
            <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
              <paper-listbox class="dropdown-content" selected="{{_selectedStep}}" slot="dropdown-content">
                <template is="dom-repeat" items="[[steplist]]">
                  <paper-item>[[item]]</paper-item>
                </template>
              </paper-listbox>
            </paper-dropdown-menu>
          </template>
          <template is="dom-if" if="{{microsteps.length}}">
            <div class="title">MicroStep<span class="counter">([[computedLength(microsteps)]])</span></div>
            <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
              <paper-listbox class="dropdown-content" selected="{{_selectedBatch}}" slot="dropdown-content">
                <template is="dom-repeat" items="[[microsteps]]">
                  <paper-item>[[item]]</paper-item>
                </template>
              </paper-listbox>
            </paper-dropdown-menu>
          </template>
        </div>
      </div>
    </div>
    <div id="directory-content" class="tab-content hidden">
      <div id="menubox" style="padding-top: 10px">
        <details>
          <summary id="root" on-click="_getdata">目录</summary>
        </details>
      </div>
    </div>
    <div id="search-content" class="tab-content hidden">
      <div class="control-holder" style="display: flex; align-items: center;">
        <tf-graph-node-search
          selected-node="{{selectedNode}}"
          expand-node="{{expandNode}}"
          render-hierarchy="[[renderHierarchy]]"
          menu="[[menu]]"
          selected-side="{{selectedSide}}"
        ></tf-graph-node-search>
        <paper-dropdown-menu id="searchOption" label="请选择" style="margin-left: 20px; width: 75px;">
          <paper-listbox slot="dropdown-content" id="dropdown">
            <paper-item value="NPU" on-click="_searchNpu">NPU</paper-item>
            <paper-item value="标杆" on-click="_searchBench">Bench</paper-item>
          </paper-listbox>
        </paper-dropdown-menu>
      </div>
      <template is="dom-if" if="{{colorSetChanged.length}}">
        <div class="container" style="display: flex; flex-direction: column;">
          <div class="title">精度筛选 <span class="counter">([[colorSetChanged.length]])</span></div>
          <div class="run-dropdown" style="margin-top: 8px; display: flex; flex-direction: column;">
            <template is="dom-repeat" items="[[colorSetChanged]]">
              <div class="color-option" style="display: flex; align-items: center;">
                <paper-checkbox id="checkbox-[[index]]" on-click="_toggleCheckbox"></paper-checkbox>
                <div
                  style="width: 12px; height: 12px; background-color: [[item.0]]; margin-right: 8px; border: 1px solid gray;"
                ></div>
                [[item.1.value]]
              </div>
            </template>
          </div>
        </div>
      </template>
      <template is="dom-if" if="{{precisionmenu || precisionmenu === ''}}">
        <div class="container" style="display: flex; align-items: center; padding-top: 10px;">
          <div class="title">按精度筛选 <span class="counter">([[precisionmenu.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown" data-id="npu-dropdown">
            <paper-listbox class="dropdown-content" slot="dropdown-content">
              <template is="dom-repeat" items="[[precisionmenu]]">
                <paper-item on-click="_observePrecsionNode">[[item]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <div>
        <button data-action="previous" on-click="_handlePrecisonSearch">搜索上一个</button>
        <button data-action="next" on-click="_handlePrecisonSearch">搜索下一个</button>
      </div>
      <template is="dom-if" if="{{Bench_unmatched || Bench_unmatched === ''}}">
        <div class="container" style="display: flex; align-items: center; padding-top: 10px;">
          <div class="title">标杆侧未匹配节点 <span class="counter">([[Bench_unmatched.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown" data-id="bench-dropdown">
            <paper-listbox class="dropdown-content" slot="dropdown-content">
              <template is="dom-repeat" items="[[Bench_unmatched]]">
                <paper-item on-click="_observeBenchUnMatchedNode">[[item]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <div>
        <button data-action="previous" on-click="_handleUnmatchSearch">搜索上一个</button>
        <button data-action="next" on-click="_handleUnmatchSearch">搜索下一个</button>
      </div>
    </div>
    <div id="match-content" class="tab-content hidden">
      <div class="title">未匹配节点:</div>
      <template is="dom-if" if="{{NPU_unmatched || NPU_unmatched === ''}}">
        <div class="container" style="display: flex; align-items: center;">
          <div class="title">NPU <span class="counter">([[NPU_unmatched.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
            <paper-listbox class="dropdown-content" slot="dropdown-content" selected="{{_selectedNpuMatchMenu}}">
              <template is="dom-repeat" items="[[NPU_unmatched]]">
                <paper-item on-click="_observeNPUUnMatchedNode">[[item]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <template is="dom-if" if="{{Bench_unmatched || Bench_unmatched === ''}}">
        <div class="container" style="display: flex; align-items: center;">
          <div class="title">标杆 <span class="counter">([[Bench_unmatched.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
            <paper-listbox class="dropdown-content" slot="dropdown-content" selected="{{_selectedBenchMatchMenu}}">
              <template is="dom-repeat" items="[[Bench_unmatched]]">
                <paper-item on-click="_observeBenchUnMatchedNode">[[item]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <div><button on-click="_handleMatchedNodesClick">匹配节点</button></div>
      <div class="title" style="padding-top: 30px">已匹配节点:</div>
      <template is="dom-if" if="{{matched || matched === ''}}">
        <div class="container" style="display: flex; align-items: center;">
          <div class="title">匹配列表 <span class="counter">([[matched.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
            <paper-listbox class="dropdown-content" slot="dropdown-content">
              <template is="dom-repeat" items="[[matched]]">
                <paper-item>[[item]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <template is="dom-if" if="{{NPU_matched || NPU_matched === ''}}">
        <div class="container" style="display: flex; align-items: center;">
          <div class="title">NPU <span class="counter">([[NPU_matched.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
            <paper-listbox class="dropdown-content" slot="dropdown-content" selected="{{_selectedUnMatchMenu}}">
              <template is="dom-repeat" items="[[NPU_matched]]">
                <paper-item on-click="_observeNPUMatchedNode">[[item]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <template is="dom-if" if="{{Bench_matched || Bench_matched === ''}}">
        <div class="container" style="display: flex; align-items: center;">
          <div class="title">标杆 <span class="counter">([[Bench_matched.length]])</span></div>
          <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
            <paper-listbox class="dropdown-content" slot="dropdown-content" selected="{{_selectedUnMatchMenu}}">
              <template is="dom-repeat" items="[[Bench_matched]]">
                <paper-item on-click="_observeBenchMatchedNode">[[item]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <div><button on-click="_handleUnMatchedNodesClick">取消匹配</button></div>
    </div>
    <div class="holder">
      <button class="legend-toolbar" on-click="_toggleLegendOpen">
        <span class="toggle-legend-text">Legend</span>
        <iron-icon icon="[[_getToggleLegendIcon(_legendOpened)]]" class="toggle-legend-button"> </iron-icon>
      </button>
      <iron-collapse opened="[[_legendOpened]]" class="legend-content">
        <!-- Color-mode-specific legend items -->
        <div class="color-text">
          <div class="color-legend-row">
            <tf-graph-icon type="META" height="16" fill-override="#eee" stroke-override="#a6a6a6"></tf-graph-icon>
            <span class="color-legend-value">Module or Operators</span>
          </div>
        </div>

        <!-- Common legend items -->
        <div>
          <table>
            <tbody>
              <tr>
                <td>
                  <tf-graph-icon type="OP" height="16"></tf-graph-icon>
                </td>
                <td>
                  Unexpanded Module or Operators
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      <div class="custom-tooltip">
                        Unexpandable Node: It can be an Api, operator or module. It cannot be expanded because it has no
                        subnodes
                      </div>
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <tf-graph-icon type="API_LIST" height="16"></tf-graph-icon>
                </td>
                <td>
                  Api List
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      <div class="custom-tooltip">Apis between modules</div>
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <svg class="icon"></svg>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </iron-collapse>
    </div>
    <div class="holder">
      <button class="legend-toolbar" on-click="_toggleColorsOpen">
        <span class="toggle-legend-text">Colors</span>
        <iron-icon icon="[[_getToggleLegendIcon(_Colors)]]" class="toggle-legend-button"> </iron-icon>
      </button>
      <iron-collapse opened="[[_Colors]]" class="legend-content">
        <!-- Common legend items -->
        <div>
          <table id="coloritems">
            <tbody></tbody>
          </table>
        </div>
      </iron-collapse>
    </div>
  `;
  // Expose values for use in template.
  ColorBy = ColorBy;

  // Public API.
  /**
   * @type {?tf_graph_proto.StepStats}
   */
  @property({
    type: Object,
    observer: '_statsChanged',
  })
  stats: object | null = null;
  /**
   * @type {?Object<string, boolean>}
   */
  @property({
    type: Object,
    notify: true,
  })
  devicesForStats: object | null = null;
  @property({
    type: String,
    notify: true,
  })
  colorBy: ColorBy = ColorBy.STRUCTURE;
  @property({
    type: Object,
    notify: true,
  })
  colorByParams: ColorByParams;
  @property({
    type: Array,
    observer: '_datasetsChanged',
  })
  datasets: any = [];
  /**
   * @type {tf_graph_render.RenderGraphInfo}
   */
  @property({
    type: Object,
  })
  renderHierarchy: tf_graph_render.RenderGraphInfo;
  /**
   * @type {!Selection}
   */
  @property({
    type: Object,
    notify: true,
    readOnly: true,
    computed: '_computeSelection(datasets, _selectedRunIndex, _selectedTagIndex, _selectedGraphType)',
  })
  selection: object;
  @property({
    type: Object,
    notify: true,
  })
  selectedFile: object;
  @property({
    type: Number,
    observer: '_selectedRunIndexChanged',
  })
  _selectedRunIndex: number = 0;
  @property({
    type: Boolean,
    notify: true,
  })
  traceInputs: boolean = false;
  @property({
    type: Boolean,
    notify: true,
  })
  autoExtractNodes: boolean = true;
  @property({
    type: Number,
    observer: '_selectedTagIndexChanged',
  })
  _selectedTagIndex: number = 0;
  /**
   * @type {tf_graph_common.SelectionType}
   */
  @property({
    type: String,
  })
  _selectedGraphType: string = tf_graph_common.SelectionType.OP_GRAPH;
  @property({
    type: String,
    notify: true,
  })
  selectedNode: string;
  @property({
    type: Boolean,
  })
  showSessionRunsDropdown: boolean = true;
  @property({
    type: Boolean,
  })
  showUploadButton: boolean = true;
  // This stores whether the feature for showing health pills is enabled in the first place.
  @property({ type: Boolean })
  healthPillsFeatureEnabled: boolean;
  // This stores whether to show health pills. Only relevant if healthPillsFeatureEnabled. The
  // user can toggle this value.
  @property({
    type: Boolean,
    notify: true,
  })
  healthPillsToggledOn: boolean;
  @property({
    type: Boolean,
  })
  _legendOpened: boolean = true;

  _downloadFilename = 'graph.png';

  _onGraphTypeChangedByUserGesture() {
    tf_graph_util.notifyDebugEvent({
      actionId: tb_debug.GraphDebugEventId.GRAPH_TYPE_CHANGED,
      eventLabel: this._selectedGraphType,
    });
  }

  _onColorByChangedByUserGesture() {
    tf_graph_util.notifyDebugEvent({
      actionId: tb_debug.GraphDebugEventId.NODE_COLOR_MODE_CHANGED,
      eventLabel: this.colorBy,
    });
  }

  _onTraceInputsChangedByUserGesture() {
    tf_graph_util.notifyDebugEvent({
      actionId: tb_debug.GraphDebugEventId.TRACE_INPUT_MODE_TOGGLED,
    });
  }

  _xlaClustersProvided(renderHierarchy: tf_graph_render.RenderGraphInfo | null) {
    return renderHierarchy && renderHierarchy.hierarchy && renderHierarchy.hierarchy.xlaClusters.length > 0;
  }
  _statsChanged(stats: tf_graph_proto.StepStats) {
    if (stats == null) {
      return;
    }
    var devicesForStats = {};
    var devices = _.each(stats.dev_stats, function (d) {
      // Only considered included devices.
      var include = _.some(DEVICE_NAMES_INCLUDE, function (rule) {
        return rule.regex.test(d.device);
      });
      // Exclude device names that are ignored by default.
      var exclude = _.some(DEVICE_STATS_DEFAULT_OFF, function (rule) {
        return rule.regex.test(d.device);
      });
      if (include && !exclude) {
        devicesForStats[d.device] = true;
      }
    });
    this.set('devicesForStats', devicesForStats);
  }
  @computed('devicesForStats')
  get _currentDevices(): unknown[] {
    var devicesForStats = this.devicesForStats;
    const stats = this.stats as tf_graph_proto.StepStats | null;
    const devStats: tf_graph_proto.DevStat[] = stats ? stats.dev_stats : [];
    const allDevices = devStats.map((d) => d.device);
    const devices = allDevices.filter((deviceName) => {
      return DEVICE_NAMES_INCLUDE.some((rule) => {
        return rule.regex.test(deviceName);
      });
    });
    // Devices names can be long so we remove the longest common prefix
    // before showing the devices in a list.
    const suffixes = tf_graph_util.removeCommonPrefix(devices);
    if (suffixes.length == 1) {
      const found = suffixes[0].match(DEVICE_NAME_REGEX);
      if (found) {
        suffixes[0] = found[1];
      }
    }
    return devices.map((device, i) => {
      let ignoredMsg: string | null = null;
      // TODO(stephanwlee): this should probably bail on the first match or
      // do something useful with multiple rule.msgs.
      DEVICE_STATS_DEFAULT_OFF.forEach((rule) => {
        if (rule.regex.test(device)) {
          ignoredMsg = rule.msg;
        }
      });
      return {
        device: device,
        suffix: suffixes[i],
        used: devicesForStats?.[device],
        ignoredMsg: ignoredMsg,
      };
    });
  }
  _deviceCheckboxClicked(event: Event) {
    // Update the device map.
    const input = event.target as HTMLInputElement;
    const devicesForStats: DeviceForStats = Object.assign({}, this.devicesForStats) as DeviceForStats;
    const device = input.value;
    if (input.checked) {
      devicesForStats[device] = true;
    } else {
      delete devicesForStats[device];
    }
    this.set('devicesForStats', devicesForStats);
  }
  _numTags(datasets: Dataset, _selectedRunIndex: number) {
    return this._getTags(datasets, _selectedRunIndex).length;
  }
  _getTags(datasets: Dataset, _selectedRunIndex: number) {
    if (!datasets || !datasets[_selectedRunIndex]) {
      return [];
    }
    return datasets[_selectedRunIndex].tags;
  }
  _fit() {
    this.fire('fit-tap');
  }
  _isGradientColoring(stats: tf_graph_proto.StepStats, colorBy: ColorBy) {
    return GRADIENT_COMPATIBLE_COLOR_BY.has(colorBy) && stats != null;
  }
  _equals(a: any, b: any) {
    return a === b;
  }
  @computed('colorByParams')
  get _currentDeviceParams(): unknown[] {
    var colorByParams = this.colorByParams;
    const deviceParams = colorByParams.device.filter((param) => {
      return DEVICE_NAMES_INCLUDE.some((rule) => {
        return rule.regex.test(param.device);
      });
    });
    // Remove common prefix and merge back corresponding color. If
    // there is only one device then remove everything up to "/device:".
    const suffixes = tf_graph_util.removeCommonPrefix(deviceParams.map((d) => d.device));
    if (suffixes.length == 1) {
      var found = suffixes[0].match(DEVICE_NAME_REGEX);
      if (found) {
        suffixes[0] = found[1];
      }
    }
    return deviceParams.map((d, i) => {
      return { device: suffixes[i], color: d.color };
    });
  }
  @computed('colorByParams')
  get _currentXlaClusterParams(): unknown[] {
    var colorByParams = this.colorByParams;
    return colorByParams.xla_cluster;
  }
  @computed('colorByParams', 'colorBy')
  get _currentGradientParams(): object | null {
    var colorByParams = this.colorByParams;
    var colorBy = this.colorBy;
    if (!this._isGradientColoring(this.stats as any, colorBy)) {
      return null;
    }
    const params: ColorParams = colorByParams[colorBy];
    let minValue = params.minValue;
    let maxValue = params.maxValue;
    if (colorBy === ColorBy.MEMORY) {
      // TODO: go/ts51upgrade - Auto-added to unblock TS5.1 migration.
      //   TS2322: Type 'string' is not assignable to type 'number'.
      // @ts-ignore
      minValue = tf_graph_util.convertUnitsToHumanReadable(minValue, tf_graph_util.MEMORY_UNITS);
      // TODO: go/ts51upgrade - Auto-added to unblock TS5.1 migration.
      //   TS2322: Type 'string' is not assignable to type 'number'.
      // @ts-ignore
      maxValue = tf_graph_util.convertUnitsToHumanReadable(maxValue, tf_graph_util.MEMORY_UNITS);
    } else if (colorBy === ColorBy.COMPUTE_TIME) {
      // TODO: go/ts51upgrade - Auto-added to unblock TS5.1 migration.
      //   TS2322: Type 'string' is not assignable to type 'number'.
      // @ts-ignore
      minValue = tf_graph_util.convertUnitsToHumanReadable(minValue, tf_graph_util.TIME_UNITS);
      // TODO: go/ts51upgrade - Auto-added to unblock TS5.1 migration.
      //   TS2322: Type 'string' is not assignable to type 'number'.
      // @ts-ignore
      maxValue = tf_graph_util.convertUnitsToHumanReadable(maxValue, tf_graph_util.TIME_UNITS);
    }
    return {
      minValue,
      maxValue,
      startColor: params.startColor,
      endColor: params.endColor,
    };
  }
  download() {
    this.fire('download-image-requested', this._downloadFilename);
  }
  _updateFileInput(e: Event) {
    const file = (e.target as HTMLInputElement).files?.[0];
    if (!file) return;
    // Strip off everything before the last "/" and strip off the file
    // extension in order to get the name of the PNG for the graph.
    let filePath = file.name;
    const dotIndex = filePath.lastIndexOf('.');
    if (dotIndex >= 0) {
      filePath = filePath.substring(0, dotIndex);
    }
    const lastSlashIndex = filePath.lastIndexOf('/');
    if (lastSlashIndex >= 0) {
      filePath = filePath.substring(lastSlashIndex + 1);
    }
    this._setDownloadFilename(filePath);
    this.set('selectedFile', e);

    tf_graph_util.notifyDebugEvent({
      actionId: tb_debug.GraphDebugEventId.UPLOADED_GRAPH_FROM_FILESYSTEM,
    });
  }
  _datasetsChanged(newDatasets: Dataset, oldDatasets: Dataset) {
    if (oldDatasets != null) {
      // Select the first dataset by default.
      this._selectedRunIndex = 0;
    }
    this._setDownloadFilename(this.datasets[this._selectedRunIndex]?.name);
  }
  _computeSelection(
    datasets: Dataset,
    _selectedRunIndex: number,
    _selectedTagIndex: number,
    _selectedGraphType: tf_graph_common.SelectionType,
  ) {
    if (!datasets[_selectedRunIndex] || !datasets[_selectedRunIndex].tags[_selectedTagIndex]) {
      return null;
    }
    return {
      run: datasets[_selectedRunIndex].name,
      tag: datasets[_selectedRunIndex].tags[_selectedTagIndex].tag,
      type: _selectedGraphType,
    };
  }
  _selectedRunIndexChanged(runIndex: number) {
    if (!this.datasets) return;
    // Reset the states when user pick a different run.
    this.colorBy = ColorBy.STRUCTURE;
    this._selectedTagIndex = 0;
    this._selectedGraphType = this._getDefaultSelectionType();
    this.traceInputs = false; // Set trace input to off-state.
    this._setDownloadFilename(this.datasets[runIndex]?.name);
  }
  _selectedTagIndexChanged(): void {
    this._selectedGraphType = this._getDefaultSelectionType();
  }
  _getDefaultSelectionType(): tf_graph_common.SelectionType {
    const { datasets, _selectedRunIndex: run, _selectedTagIndex: tag } = this;
    if (!datasets || !datasets[run] || !(datasets[run] as any).tags[tag] || (datasets[run] as any).tags[tag].opGraph) {
      return tf_graph_common.SelectionType.OP_GRAPH;
    }
    const datasetForRun = datasets[run] as any;
    if (datasetForRun.tags[tag].profile) {
      return tf_graph_common.SelectionType.PROFILE;
    }
    if (datasetForRun.tags[tag].conceptualGraph) {
      return tf_graph_common.SelectionType.CONCEPTUAL_GRAPH;
    }
    return tf_graph_common.SelectionType.OP_GRAPH;
  }
  _getFile() {
    (this.$$('#file') as HTMLElement).click();
  }
  _setDownloadFilename(name?: string) {
    this._downloadFilename = (name || 'graph') + '.png';
  }
  _statsNotNull(stats: tf_graph_proto.StepStats) {
    return stats !== null;
  }
  _toggleLegendOpen(): void {
    this.set('_legendOpened', !this._legendOpened);
  }
  _getToggleLegendIcon(legendOpened: boolean): string {
    // This seems counter-intuitive, but actually makes sense because the
    // expand-more button points downwards, and the expand-less button points
    // upwards. For most collapsibles, this works because the collapsibles
    // expand in the downwards direction. This collapsible expands upwards
    // though, so we reverse the icons.
    return legendOpened ? 'expand-more' : 'expand-less';
  }
  _getSelectionOpGraphDisabled(datasets: Dataset, _selectedRunIndex: number, _selectedTagIndex: number) {
    return (
      !datasets[_selectedRunIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex].opGraph
    );
  }
  _getSelectionProfileDisabled(datasets: Dataset, _selectedRunIndex: number, _selectedTagIndex: number) {
    return (
      !datasets[_selectedRunIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex].profile
    );
  }
  _getSelectionConceptualGraphDisabled(datasets: Dataset, _selectedRunIndex: number, _selectedTagIndex: number) {
    return (
      !datasets[_selectedRunIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex].conceptualGraph
    );
  }
}
