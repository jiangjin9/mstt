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

import { customElement, property } from '@polymer/decorators';
import { html, PolymerElement } from '@polymer/polymer';
import '../polymer/irons_and_papers';
import { LegacyElementMixin } from '../polymer/legacy_element_mixin';
import * as tf_graph from '../tf_graph_common/graph';
import { Hierarchy } from '../tf_graph_common/hierarchy';
import * as tf_graph_render from '../tf_graph_common/render';
import '../tf_graph_debugger_data_card/tf-graph-debugger-data-card';
import '../tf_graph_op_compat_card/tf-graph-op-compat-card';
import './tf-node-info';

@customElement('tf-graph-info')
class TfGraphInfo extends LegacyElementMixin(PolymerElement) {
  static readonly template = html`
    <style>
      :host {
        background: var(--secondary-background-color);
        font-size: 12px;
        margin: 0;
        padding: 0;
        display: block;
        overflow-x: hidden;
        overflow-y: auto;
      }
      h2 {
        padding: 0;
        text-align: center;
        margin: 0;
      }
    </style>
    <template is="dom-if" if="{{_checkSelected(selectedNode, selectedEdge)}}">
      <paper-material elevation class="card">
        <tf-node-info
          id="node-info"
          graph-hierarchy="[[graphHierarchy]]"
          render-hierarchy="[[renderHierarchy]]"
          flat-graph="[[graph]]"
          selected-node="{{selectedNode}}"
          selected-edge="[[selectedEdge]]"
          node-include="[[selectedNodeInclude]]"
          highlighted-node="{{highlightedNode}}"
          tooltips="[[tooltips]]"
        >
        </tf-node-info>
      </paper-material>
    </template>
  `;
  @property({ type: String })
  override title: string;
  @property({ type: Object })
  graphHierarchy: Hierarchy;
  @property({ type: Object })
  graph: tf_graph.SlimGraph;
  @property({ type: Object })
  renderHierarchy: tf_graph_render.RenderGraphInfo;
  @property({ type: String })
  compatNodeTitle: string;
  // Two-ways
  @property({
    type: String,
    notify: true,
  })
  selectedNode: string;
  /** @type {string?} */
  @property({
    type: String,
    notify: true,
  })
  highlightedNode: string;
  @property({
    type: Object,
    notify: true,
  })
  selectedEdge: tf_graph_render.EdgeData;
  // The enum value of the include property of the selected node.
  @property({
    type: Number,
    notify: true,
  })
  selectedNodeInclude: number;
  // Whether debugger data is enabled for this instance of Tensorboard.
  @property({ type: Boolean })
  debuggerDataEnabled: boolean;
  @property({ type: Object })
  tooltips: object;

  ready() {
    super.ready();

    this.addEventListener('node-list-item-click', this._nodeListItemClicked.bind(this));
    this.addEventListener('node-list-item-mouseover', this._nodeListItemMouseover.bind(this));
    this.addEventListener('node-list-item-mouseout', this._nodeListItemMouseout.bind(this));
  }
  _nodeListItemClicked(event) {
    this.selectedNode = event.detail.nodeName;
    this.selectedEdge = null!;
  }
  _nodeListItemMouseover(event) {
    this.highlightedNode = event.detail.nodeName;
  }
  _nodeListItemMouseout() {
    this.highlightedNode = null!;
  }
  _checkSelected(node, edge) {
    if (node === 'refresh') return true; // refresh 通过校验，刷新信息看板.
    return (node && this.graphHierarchy.node(node)) || !!edge;
  }
}
