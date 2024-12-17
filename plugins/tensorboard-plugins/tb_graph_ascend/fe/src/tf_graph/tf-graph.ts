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

import { customElement, observe, property } from '@polymer/decorators';
import { html, PolymerElement } from '@polymer/polymer';
import * as d3 from 'd3';
import * as _ from 'lodash';
import '../polymer/irons_and_papers';
import { LegacyElementMixin } from '../polymer/legacy_element_mixin';
import * as tb_debug from '../tb_debug';
import * as tf_graph from '../tf_graph_common/graph';
import * as tf_graph_hierarchy from '../tf_graph_common/hierarchy';
import * as tf_graph_render from '../tf_graph_common/render';
import * as tf_graph_scene from '../tf_graph_common/scene';
import * as tf_graph_util from '../tf_graph_common/util';
import './tf-graph-scene';
import { Selection } from '../tf_graph_controls/tf-graph-controls';
import { getRouter } from '../tf_backend/router';
import { fetchPbTxt, parseGraphPbTxt } from '../tf_graph_common/parser';
import * as tf_hierarchy from '../tf_graph_common/hierarchy';
import * as tf_graph_parser from '../tf_graph_common/parser';

@customElement('tf-graph')
class TfGraph extends LegacyElementMixin(PolymerElement) {
  static readonly template = html`
    <style>
      .container {
        width: 100%;
        height: 100%;
        background: white;
        box-shadow: 0 1px 5px rgba(0, 0, 0, 0.2);
      }

      .vertical {
        width: 100%;
        height: 100%;
        @apply --layout-vertical;
      }

      .auto {
        @apply --layout-flex-auto;
        @apply --layout-vertical;
      }

      h2 {
        text-align: center;
      }

      paper-button {
        text-transform: none;
      }
    </style>


    <div class="container">
      <div class="vertical">
   
        <template is="dom-if" if="[[title]]">
          <h2>[[title]]</h2>
        </template>
        <tf-graph-scene
          id="scene"
          class="auto"
          render-hierarchy="[[renderHierarchy]]"
          highlighted-node="[[_getVisible(highlightedNode)]]"
          selected-node="{{selectedNode}}"
          selected-edge="{{selectedEdge}}"
          progress="[[progress]]"
          node-context-menu-items="[[nodeContextMenuItems]]"
          handle-edge-selected="[[handleEdgeSelected]]"
          trace-inputs="[[traceInputs]]"
        ></tf-graph-scene>
      </div>
    </div>
  `;
  @property({
    type: Object,
    notify: true,
    observer: '_graphChanged',
  })
  graphHierarchy: tf_graph_hierarchy.Hierarchy;
  @property({ type: Object })
  basicGraph: tf_graph.SlimGraph;
  @property({ type: Object })
  stats: object;
  @property({ type: Object })
  devicesForStats: object;
  @property({ type: Object })
  hierarchyParams: tf_graph_hierarchy.HierarchyParams;
  @property({
    type: Object,
    notify: true,
  })
  progress: object;
  @property({ type: String })
  override title: string;

  @property({
    type: String,
    notify: true,
  })
  selectedNode: string;

  @property({
    type: Object,
    notify: true,
  })
  selectedEdge: object;
  @property({ type: Object })
  _lastSelectedEdgeGroup: any;
  @property({ type: Object })
  _lastHighlightedEdgeGroup: any;
  @property({
    type: String,
    notify: true,
  })
  highlightedNode: string;
  @property({
    type: Object,
    notify: true,
  })
  highlightedEdge: tf_graph_render.EdgeData;
  @property({
    type: Object,
    readOnly: true,
    notify: true,
  })
  renderHierarchy: tf_graph_render.RenderGraphInfo;
  @property({ type: Boolean })
  traceInputs: boolean;
  @property({ type: Array })
  nodeContextMenuItems: unknown[];
  @property({
    type: Number,
  })
  _renderDepth: number = 1;
  @property({
    type: Boolean,
  })
  _allowGraphSelect: boolean = true;
  @property({
    type: Object,
  })
  edgeWidthFunction: any = '';
  @property({
    type: Object,
  })
  handleNodeSelected: any = '';
  @property({
    type: Object,
  })
  edgeLabelFunction: any = '';
  @property({
    type: Object,
  })
  handleEdgeSelected: any = '';
  @property({
    type: Object,
  })
  selection: Selection;
  /**
   * Pans to a node. Assumes that the node exists.
   * @param nodeName {string} The name of the node to pan to.
   */
  panToNode(nodeName) {
    (this.$$('tf-graph-scene') as any).panToNode(nodeName);
  }
  @observe('graphHierarchy', 'edgeWidthFunction', 'handleNodeSelected', 'edgeLabelFunction', 'handleEdgeSelected')
  _buildNewRenderHierarchy() {
    var graphHierarchy = this.graphHierarchy;
    if (!graphHierarchy) return;
    this._buildRenderHierarchy(graphHierarchy);
  }
  @observe('stats', 'devicesForStats')
  _statsChanged() {
    var stats = this.stats;
    var devicesForStats = this.devicesForStats;
    if (this.graphHierarchy) {
      if (stats && devicesForStats) {
        tf_graph.joinStatsInfoWithGraph(this.basicGraph, stats as any, devicesForStats as any);
        tf_graph_hierarchy.joinAndAggregateStats(this.graphHierarchy, stats as any);
      }
      // Recompute the rendering information.
      this._buildRenderHierarchy(this.graphHierarchy);
    }
  }
  ready() {
    super.ready();

    this.addEventListener('graph-select', this._graphSelected.bind(this));
    this.addEventListener('disable-click', this._disableClick.bind(this));
    this.addEventListener('enable-click', this._enableClick.bind(this));
    // Nodes
    this.addEventListener('node-toggle-expand', this._nodeToggleExpand.bind(this));
    document.addEventListener('menu-expand-node-changed', this._handleMenuExpandNodeChanged.bind(this));
    document.addEventListener('parent-node-toggle-expand', this._parentNodeToggleExpand.bind(this));
    this.addEventListener('node-select', this._nodeSelected.bind(this));
    this.addEventListener('node-highlight', this._nodeHighlighted.bind(this));
    this.addEventListener('node-unhighlight', this._nodeUnhighlighted.bind(this));
    this.addEventListener('node-toggle-extract', this._nodeToggleExtract.bind(this));
    this.addEventListener('node-toggle-seriesgroup', this._nodeToggleSeriesGroup.bind(this));
    // Edges
    this.addEventListener('edge-select', this._edgeSelected.bind(this));
    this.addEventListener('edge-highlight', this._edgeHighlighted.bind(this));
    this.addEventListener('edge-unhighlight', this._edgeUnhighlighted.bind(this));

    // Annotations

    /* Note: currently highlighting/selecting annotation node has the same
     * behavior as highlighting/selecting actual node so we point to the same
     * set of event listeners.  However, we might redesign this to be a bit
     * different.
     */
    this.addEventListener('annotation-select', this._nodeSelected.bind(this));
    this.addEventListener('annotation-highlight', this._nodeHighlighted.bind(this));
    this.addEventListener('annotation-unhighlight', this._nodeUnhighlighted.bind(this));
  }
  _buildRenderHierarchy(graphHierarchy) {
    if (graphHierarchy.root.type !== tf_graph.NodeType.META) {
      // root must be metanode but sometimes Polymer's dom-if has not
      // remove tf-graph element yet in <tf-node-info>
      // and thus mistakenly pass non-metanode to this module.
      return;
    }

    // Certain Polymer property setter are dynamically generated and is not properly
    // typed.
    const anyThis = this as any;

    const renderGraph = tf_graph_util.time(
      'new tf_graph_render.Hierarchy',
      () => {
        const renderGraph = new tf_graph_render.RenderGraphInfo(graphHierarchy, !!this.stats /** displayingStats */);
        renderGraph.edgeLabelFunction = this.edgeLabelFunction;
        renderGraph.edgeWidthFunction = this.edgeWidthFunction;
        // Producing the 'color by' parameters to be consumed
        // by the tf-graph-controls panel. It contains information about the
        // min and max values and their respective colors, as well as list
        // of devices with their respective colors.
        function getColorParamsFromScale(scale) {
          return {
            minValue: scale.domain()[0],
            maxValue: scale.domain()[1],
            startColor: scale.range()[0],
            endColor: scale.range()[1],
          };
        }

        return renderGraph;
      },
      tb_debug.GraphDebugEventId.RENDER_BUILD_HIERARCHY,
    );

    anyThis._setRenderHierarchy(renderGraph);
  }
  _getVisible(name) {
    if (!name) {
      return name;
    }
    return this.renderHierarchy.getNearestVisibleAncestor(name);
  }
  fit() {
    (this.$.scene as any).fit();
  }
  getImageBlob(): Promise<Blob> {
    return (this.$.scene as any).getImageBlob();
  }
  _graphChanged() {
    if (!this.graphHierarchy) {
      return;
    }

    this.graphHierarchy.addListener(tf_graph_hierarchy.HierarchyEvent.TEMPLATES_UPDATED, () => {
      (this.$.scene as any).nodeColorsChanged();
    });

    // When a new graph is loaded, fire this event so that there is no
    // info-card being displayed for the previously-loaded graph.
    this.fire('graph-select');
  }
  _graphSelected(event) {
    // Graph selection is not allowed during an active zoom event, as the
    // click seen during a zoom/pan is part of the zooming and does not
    // indicate a user desire to click on a specific section of the graph.
    if (this._allowGraphSelect) {
      // this.set('selectedNode', null);
      this.set('selectedEdge', null);
    }
    // Reset this variable as a bug in d3 zoom behavior can cause zoomend
    // callback not to be called if a right-click happens during a zoom event.
    this._allowGraphSelect = true;
  }
  _disableClick(event) {
    this._allowGraphSelect = false;
  }
  _enableClick(event) {
    this._allowGraphSelect = true;
  }
  @observe('selectedNode')
  // Called when the selected node changes, ie there is a new selected node or
  // the current one is unselected.
  _selectedNodeChanged() {
    var selectedNode = this.selectedNode;
    if (this.handleNodeSelected) {
      // A higher-level component provided a callback. Run it.
      this.handleNodeSelected(selectedNode);
    }
  }
  @observe('selectedNode')
  async _menuSelectedNodeExpand() {
    if (this.renderHierarchy.renderedOpNames.includes(this.selectedNode) || this.selectedNode == '') {
      return;
    } else {
      const current = this.selectedNode;
      const params = new URLSearchParams();
      if (this.selection.tag) {
        params.set('tag', this.selection.tag);
      }
      const hasBNode = this.renderHierarchy.renderedOpNames.some((name: string) => name.startsWith('B___'));
      if (hasBNode) {
        params.set('node', this.selectedNode);
      } else {
        params.set('node', `N___${this.selectedNode}`);
      }
      const nodeMap = this.renderHierarchy.hierarchy.getNodeMap();
      const expandnodesPath = getRouter().pluginRouteForSrc('graph_ascend', '/expandnodes', params);
      let nodeName = '';
      try {
        const compomentsStr = await tf_graph_parser.fetchPbTxt(expandnodesPath);
        let compoments;
        try {
          compoments = JSON.parse(new TextDecoder().decode(compomentsStr).replace(/'/g, '"')) as object;
        } catch (e) {
          console.error('Parse tooltips failed, please check the format of tooltips in the input vis file');
        }
        if (compoments[1].length === 0 && compoments[2].length === 0) {
          return;
        }
        for (const i of compoments[1]) {
          nodeName = compoments[0] + i;
          const renderNode = this.renderHierarchy.getRenderNodeByName(nodeName);
          if (nodeName in nodeMap && !renderNode.expanded) {
            await this._nodeToggleExpand({ detail: { name: nodeName } });
          }
        }
        this.async(() => {
          try {
            this.set('selectedNode', ''); // 临时清空
            this.set('selectedNode', current); // 恢复原值
          } catch (e) {
            console.error('Error during async set operation:', e);
          }
        }, 175); //代码会在延迟 175 毫秒后执行, 给浏览器足够的时间来处理多层展开带来的渲染和状态变化
      } catch (error) {
        console.error('Error fetching expandnodesPath:', error);
      }
    }
  }

  @observe('selectedEdge')
  // Called when the selected edge changes, ie there is a new selected edge or
  // the current one is unselected.
  _selectedEdgeChanged() {
    var selectedEdge = this.selectedEdge;
    this._deselectPreviousEdge();
    // Visually mark this new edge as selected.
    if (selectedEdge) {
      this._lastSelectedEdgeGroup.classed(tf_graph_scene.Class.Edge.SELECTED, true);
      // Update the color of the marker too if the edge has one.
      this._updateMarkerOfSelectedEdge(selectedEdge, true);
    }
    if (this.handleEdgeSelected) {
      // A higher-level component provided a callback. Run it.
      this.handleEdgeSelected(selectedEdge);
    }
  }
  @observe('highlightedEdge')
  // Called when the highlighted edge changes.
  _highlightedEdgeChange() {
    let highlightedEdge = this.highlightedEdge;
    this._lastHighlightedEdgeGroup.classed(tf_graph_scene.Class.Edge.HIGHLIGHTED, !!highlightedEdge);
    if (highlightedEdge) {
      this._updateMarkerOfSelectedEdge(highlightedEdge, false);
    } else {
      this._lastHighlightedEdgeGroup
        .selectAll('path.' + tf_graph_scene.Class.Edge.LINE)
        .each((d: tf_graph_render.EdgeData, i) => {
          // Reset its marker.
          if (
            d.label &&
            (d.v !== (this.selectedEdge as any)?.v ||
              d.w !== (this.selectedEdge as any)?.w ||
              d.id !== (this.selectedEdge as any)?.id)
          ) {
            const paths = this._lastHighlightedEdgeGroup.selectAll('path.edgeline');
            if (d.label.startMarkerId) {
              paths.style('marker-start', `url(#${d.label.startMarkerId.replace('highlighted', 'dataflow')})`);
            }
            if (d.label.endMarkerId) {
              paths.style('marker-end', `url(#${d.label.endMarkerId.replace('highlighted', 'dataflow')})`);
            }
          }
        });
    }
  }
  // Called only when a new (non-null) node is selected.
  _nodeSelected(event) {
    if (this._allowGraphSelect) {
      this.set('selectedNode', event.detail.name);
      this.set('selectedEdge', null);
    }
    // Reset this variable as a bug in d3 zoom behavior can cause zoomend
    // callback not to be called if a right-click happens during a zoom event.
    this._allowGraphSelect = true;
  }
  _edgeSelected(event) {
    if (this._allowGraphSelect) {
      this.set('_lastSelectedEdgeGroup', event.detail.edgeGroup);
      this.set('selectedEdge', event.detail.edgeData);
      this.set('selectedNode', null);
    }
    // Reset this variable as a bug in d3 zoom behavior can cause zoomend
    // callback not to be called if a right-click happens during a zoom event.
    this._allowGraphSelect = true;
  }
  _nodeHighlighted(event) {
    this.set('highlightedNode', event.detail.name);
  }
  _edgeHighlighted(event) {
    if (
      event.detail.edgeData?.v === (this.selectedEdge as any)?.v &&
      event.detail.edgeData?.w === (this.selectedEdge as any)?.w &&
      event.detail.edgeData?.id === (this.selectedEdge as any)?.id
    ) {
      return;
    }
    this.set('_lastHighlightedEdgeGroup', event.detail.edgeGroup);
    this.set('highlightedEdge', event.detail.edgeData);
  }
  _nodeUnhighlighted(event) {
    this.set('highlightedNode', null);
  }
  _edgeUnhighlighted(event) {
    this.set('highlightedEdge', null);
  }
  async _parentNodeToggleExpand(event) {
    const nodeName = event.detail.nodeData.node.name;
    const matched_node_link = event.detail.nodeData.node.matchedNodeLink;
    if (matched_node_link) {
      let matched = matched_node_link[matched_node_link.length - 1];
      this.set('selectedNode', matched);
    } else {
      const params = new URLSearchParams();
      params.set('run', this.selection.run);
      params.set('node', nodeName);
      if (this.selection.tag) {
        params.set('tag', this.selection.tag);
      }
      params.set('batch', String(this.selection.batch === -1 ? -1 : this.selection.batch - 1));
      params.set('step', String(this.selection.step === -1 ? -1 : this.selection.step - 1));
      const graphPath = getRouter().pluginRouteForSrc('graph_ascend', '/parent', params);
      const compomentsStr = await tf_graph_parser.fetchPbTxt(graphPath);
      const compoments = new TextDecoder().decode(compomentsStr).replace(/'/g, '"');
      this.set('selectedNode', compoments);
    }
  }
  _handleMenuExpandNodeChanged(event) {
    const nodeName = event.detail.name;
    const open = event.detail.open;
    const renderNode = this.renderHierarchy.getRenderNodeByName(nodeName);
    if (!renderNode.expanded && open == 'expand') {
      this._nodeToggleExpand({ detail: { name: nodeName } });
    } else if (renderNode.expanded && open == 'unexpand') {
      this._nodeToggleExpand({ detail: { name: nodeName } });
    }
    this._nodeSelected({ detail: { name: nodeName } });
  }
  async _nodeToggleExpand(event) {
    // Immediately select the node that is about to be expanded.
    // this._nodeSelected(event);
    // Compute the sub-hierarchy scene.
    const nodeName = event.detail.name;
    const renderNode = this.renderHierarchy.getRenderNodeByName(nodeName);
    // Op nodes are not expandable.
    if (renderNode.node.type === tf_graph.NodeType.OP) {
      return;
    }
    if (!renderNode.expanded && !this.renderHierarchy.checkSubhierarchy(nodeName)) {
      const params = new URLSearchParams();
      params.set('run', this.selection.run);
      params.set('node', renderNode.node.name || '');
      if (this.selection.tag) {
        params.set('tag', this.selection.tag);
      }
      params.set('batch', String(this.selection.batch === -1 ? -1 : this.selection.batch - 1));
      params.set('step', String(this.selection.step === -1 ? -1 : this.selection.step - 1));
      const graphPath = getRouter().pluginRouteForSrc('graph_ascend', '/subgraph', params);
      const arrayBuffer = await fetchPbTxt(graphPath); // 等待 fetchPbTxt 完成
      const graphDef = await parseGraphPbTxt(arrayBuffer); // 等待 parseGraphPbTxt 完成
      const slimGraph = await tf_graph.build(graphDef, tf_graph.DefaultBuildParams, undefined); // 等待 tf_graph.build 完成
      tf_hierarchy.update(this.renderHierarchy.hierarchy, slimGraph, nodeName);
      this.renderHierarchy.buildSubhierarchy(nodeName, slimGraph);
      renderNode.expanded = !renderNode.expanded;
      this.async(() => {
        (this.$.scene as any).setNodeExpanded(renderNode);
      }, 75);
    } else {
      renderNode.expanded = !renderNode.expanded;
      this.async(() => {
        (this.$.scene as any).setNodeExpanded(renderNode);
      }, 75);
    }
  }

  _nodeToggleExtract(event) {
    // Toggle the include setting of the specified node appropriately.
    var nodeName = event.detail.name;
    this.nodeToggleExtract(nodeName);
  }
  nodeToggleExtract(nodeName: string) {
    const renderNode = this.renderHierarchy.getRenderNodeByName(nodeName);
    if (renderNode.node.include == tf_graph.InclusionType.INCLUDE) {
      renderNode.node.include = tf_graph.InclusionType.EXCLUDE;
    } else if (renderNode.node.include == tf_graph.InclusionType.EXCLUDE) {
      renderNode.node.include = tf_graph.InclusionType.INCLUDE;
    } else {
      renderNode.node.include = this.renderHierarchy.isNodeAuxiliary(renderNode)
        ? tf_graph.InclusionType.INCLUDE
        : tf_graph.InclusionType.EXCLUDE;
    }
    // Rebuild the render hierarchy.
    this._buildRenderHierarchy(this.graphHierarchy);

    tf_graph_util.notifyDebugEvent({
      actionId: tb_debug.GraphDebugEventId.NODE_AUXILIARY_EXTRACTION_CHANGED,
      eventLabel:
        renderNode.node.include === tf_graph.InclusionType.INCLUDE ? 'Auxiliary to Main' : 'Main to Auxiliary',
    });
  }
  _nodeToggleSeriesGroup(event) {
    // Toggle the group setting of the specified node appropriately.
    var nodeName = event.detail.name;
    this.nodeToggleSeriesGroup(nodeName);
  }
  nodeToggleSeriesGroup(nodeName) {
    this.set('progress', {
      value: 0,
      msg: '',
    });
    var tracker = tf_graph_util.getTracker(this);
    var hierarchyTracker = tf_graph_util.getSubtaskTracker(tracker, 100, 'Namespace hierarchy');

    // Toggle the node's group type, setting to 'UNGROUP' if unspecified.
    const newHierarchyParams = {
      ...this.hierarchyParams,
      seriesMap: this.graphHierarchy.buildSeriesGroupMapToggled(nodeName),
    };

    tf_graph_hierarchy.build(this.basicGraph, newHierarchyParams, hierarchyTracker).then(
      function (graphHierarchy) {
        this.set('graphHierarchy', graphHierarchy);
        this._buildRenderHierarchy(this.graphHierarchy);
      }.bind(this),
    );
  }
  _deselectPreviousEdge() {
    const selectedSelector = '.' + tf_graph_scene.Class.Edge.SELECTED;
    const selectedEdge = this.$.scene.shadowRoot?.querySelector(selectedSelector);
    const selectedPaths = this.$.scene.shadowRoot?.querySelectorAll('path.edgeline');
    // Visually mark the previously selected edge (if any) as deselected.
    !!selectedEdge &&
      d3
        .select(selectedEdge)
        .classed(tf_graph_scene.Class.Edge.SELECTED, false)
        .each((d: any, i) => {
          // Reset its marker.
          if (d.label && selectedPaths) {
            const paths = d3.selectAll(selectedPaths);
            if (d.label.startMarkerId) {
              paths.style('marker-start', `url(#${d.label.startMarkerId})`);
            }
            if (d.label.endMarkerId) {
              paths.style('marker-end', `url(#${d.label.endMarkerId})`);
            }
          }
        });
  }
  _updateMarkerOfSelectedEdge(selectedEdge, isSelected) {
    if (selectedEdge.label) {
      const statsName = isSelected ? 'selected-' : 'highlighted-';
      // The marker will vary based on the direction of the edge.
      const markerId = selectedEdge.label.startMarkerId || selectedEdge.label.endMarkerId;
      if (markerId) {
        // Find the corresponding marker for a selected edge.
        const selectedMarkerId = markerId.replace('dataflow-', statsName);
        let selectedMarker = this.$.scene.shadowRoot?.querySelector('#' + selectedMarkerId) as HTMLElement;
        if (!selectedMarker) {
          // The marker for a selected edge of this size does not exist yet. Create it.
          const originalMarker = this.$.scene.shadowRoot?.querySelector('#' + markerId);
          selectedMarker = originalMarker?.cloneNode(true) as HTMLElement;
          selectedMarker.setAttribute('id', selectedMarkerId);
          selectedMarker.classList.add(`${statsName}arrowhead`);
          originalMarker?.parentNode?.appendChild(selectedMarker);
        }
        // Make the path use this new marker while it is selected.
        const markerAttribute = selectedEdge.label.startMarkerId ? 'marker-start' : 'marker-end';
        if (isSelected) {
          this._lastSelectedEdgeGroup.selectAll('path.edgeline').style(markerAttribute, `url(#${selectedMarkerId})`);
        } else {
          this._lastHighlightedEdgeGroup.selectAll('path.edgeline').style(markerAttribute, `url(#${selectedMarkerId})`);
        }
      }
    }
  }
  not(x) {
    return !x;
  }
}
