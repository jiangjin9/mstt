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
import '../polymer/irons_and_papers';
import { LegacyElementMixin } from '../polymer/legacy_element_mixin';
import { Canceller } from '../tf_backend/canceller';
import { RequestManager } from '../tf_backend/requestManager';
import { getRouter } from '../tf_backend/router';
import '../tf_dashboard_common/tf-dashboard-layout';
import * as tf_storage from '../tf_storage';
import * as vz_sorting from '../vz_sorting/sorting';
import '../tf_graph_board/tf-graph-board';
import * as tf_graph_op from '../tf_graph_common/op';
import * as tf_graph_render from '../tf_graph_common/render';
import '../tf_graph_controls/tf-graph-controls';
import '../tf_graph_loader/tf-graph-dashboard-loader';

/**
 * The (string) name for the run of the selected dataset in the graph dashboard.
 */
const RUN_STORAGE_KEY = 'run';
/**
 * TODO(stephanwlee): Convert this to proper type when converting to TypeScript.
 * @typedef {{
 *   tag: ?string,
 *   displayName: string,
 *   conceptualGraph: boolean,
 *   opGraph: boolean,
 *   profile: boolean,
 * }}
 */
const TagItem = {};
/**
 * TODO(stephanwlee): Convert this to proper type when converting to TypeScript.
 * @typedef {{
 *   name: string,
 *   tags: !Array<!TagItem>,
 * }}
 */
const RunItem = {};

/**
 * tf-graph-dashboard displays a graph from a TensorFlow run.
 *
 * It has simple behavior: Creates a url-generator and run-generator
 * to talk to the backend, and then passes the runsWithGraph (list of runs with
 * associated graphs) along with the url generator into tf-graph-board for display.
 *
 * If there are multiple runs with graphs, the first run's graph is shown
 * by default. The user can select a different run from a dropdown menu.
 */
@customElement('graph-app')
class TfGraphDashboard extends LegacyElementMixin(PolymerElement) {
  static readonly template = html`
    <paper-dialog id="error-dialog" with-backdrop></paper-dialog>
    <tf-dashboard-layout>
      <tf-graph-controls
        id="controls"
        class="sidebar"
        slot="sidebar"
        devices-for-stats="{{_devicesForStats}}"
        menu="[[_menu]]"
        colors="[[_colors]]"
        colorset="[[_colorset]]"
        microsteps="[[_microsteps]]"
        steplist="[[_steplist]]"
        unmatched="[[_unmatched]]"
        matchedlist="[[_matchedlist]]"
        datasets="[[_datasets]]"
        render-hierarchy="[[_renderHierarchy]]"
        selection="{{_selection}}"
        selected-file="{{_selectedFile}}"
        selected-node="{{_selectedNode}}"
        on-fit-tap="_fit"
        trace-inputs="{{_traceInputs}}"
        auto-extract-nodes="{{_autoExtractNodes}}"
        on-download-image-requested="_onDownloadImageRequested"
      ></tf-graph-controls>
      <div class$="center [[_getGraphDisplayClassName(_selectedFile, _datasets)]]" slot="center">
        <tf-graph-dashboard-loader
          id="loader"
          datasets="[[_datasets]]"
          selection="[[_selection]]"
          selected-file="[[_selectedFile]]"
          out-graph-hierarchy="{{_graphHierarchy}}"
          out-graph="{{_graph}}"
          out-stats="{{_stats}}"
          tooltips="{{_tooltips}}"
          menu="{{_menu}}"
          colorset="{{_colorset}}"
          colors="{{_colors}}"
          microsteps="{{_microsteps}}"
          steplist="{{_steplist}}"
          unmatched="{{_unmatched}}"
          matchedlist="{{_matchedlist}}"
          progress="{{_progress}}"
          hierarchy-params="[[_hierarchyParams]]"
          compatibility-provider="[[_compatibilityProvider]]"
        ></tf-graph-dashboard-loader>
        <div class="no-data-message">
          <h3>No graph definition files were found.</h3>
          <p>
            To store a graph, create a
            <code>tf.summary.FileWriter</code>
            and pass the graph either via the constructor, or by calling its
            <code>add_graph()</code> method. You may want to check out the
            <a href="https://www.tensorflow.org/tensorboard/graphs">examining the TensorFlow graph tutorial</a>.
          </p>

          <p>
            If you’re new to using TensorBoard, and want to find out how to add data and set up your event files, check
            out the
            <a href="https://github.com/tensorflow/tensorboard/blob/master/README.md">README</a>
            and perhaps the
            <a href="https://www.tensorflow.org/get_started/summaries_and_tensorboard">TensorBoard tutorial</a>.
          </p>

          <p>
            If you think TensorBoard is configured properly, please see
            <a
              href="https://github.com/tensorflow/tensorboard/blob/master/README.md#my-tensorboard-isnt-showing-any-data-whats-wrong"
              >the section of the README devoted to missing data problems</a
            >
            and consider filing an issue on GitHub.
          </p>
        </div>
        <div class="graphboard">
          <tf-graph-board
            id="graphboard"
            selection="[[_selection]]"
            devices-for-stats="[[_devicesForStats]]"
            graph-hierarchy="[[_graphHierarchy]]"
            graph="[[_graph]]"
            hierarchy-params="[[_hierarchyParams]]"
            progress="[[_progress]]"
            debugger-data-enabled="[[_debuggerDataEnabled]]"
            debugger-numeric-alerts="[[_debuggerNumericAlerts]]"
            all-steps-mode-enabled="{{allStepsModeEnabled}}"
            render-hierarchy="{{_renderHierarchy}}"
            selected-node="{{_selectedNode}}"
            stats="[[_stats]]"
            trace-inputs="[[_traceInputs]]"
            auto-extract-nodes="[[_autoExtractNodes]]"
            tooltips="[[_tooltips]]"
          ></tf-graph-board>
        </div>
      </div>
    </tf-dashboard-layout>
    <style>
      :host /deep/ {
        font-family: 'Roboto', sans-serif;
      }

      .sidebar {
        display: flex;
        height: 100%;
      }

      .center {
        position: relative;
        height: 100%;
      }

      paper-dialog {
        padding: 20px;
      }

      .no-data-message {
        max-width: 540px;
        margin: 80px auto 0 auto;
      }

      .graphboard {
        height: 100%;
      }

      .no-graph .graphboard {
        display: none;
      }

      .center:not(.no-graph) .no-data-message {
        display: none;
      }

      a {
        color: var(--tb-link);
      }

      a:visited {
        color: var(--tb-link-visited);
      }
    </style>
  `;
  /**
   * @type {!Array<!RunItem>}
   */
  @property({
    type: Array,
  })
  _datasets: any[] = [];
  @property({
    type: Boolean,
  })
  _datasetsFetched: boolean = false;
  @property({
    type: Number,
  })
  _selectedDataset: number = 0;
  @property({ type: Object, observer: '_renderHierarchyChanged' })
  _renderHierarchy: tf_graph_render.RenderGraphInfo;
  @property({
    type: Object,
  })
  _requestManager: RequestManager = new RequestManager();
  @property({
    type: Object,
  })
  _canceller: Canceller = new Canceller();
  @property({ type: Boolean })
  _debuggerDataEnabled: boolean;
  @property({ type: Boolean })
  allStepsModeEnabled: boolean;
  @property({
    type: String,
    notify: true,
  })
  selectedNode: string;
  @property({ type: Boolean })
  _isAttached: boolean;
  // Whether this dashboard is initialized. This dashboard should only be initialized once.
  @property({ type: Boolean })
  _initialized: boolean;
  // An array of alerts (in chronological order) provided by debugging libraries on when bad
  // values (NaN, +/- Inf) appear.
  @property({
    type: Array,
    notify: true,
  })
  _debuggerNumericAlerts: unknown[] = [];
  @property({ type: Array })
  runs: unknown[];
  @property({
    type: String,
    notify: true,
    observer: '_runObserver',
  })
  run: string = tf_storage
    .getStringInitializer(RUN_STORAGE_KEY, {
      defaultValue: '',
      useLocalStorage: false,
    })
    .call(this);
  @property({
    type: Object,
  })
  _selection: object;
  @property({ type: Object })
  _compatibilityProvider: object;
  @property({ type: Boolean })
  _traceInputs: boolean;
  @property({ type: Boolean })
  _autoExtractNodes: boolean;
  @property({ type: Object })
  _selectedFile: any;
  override attached() {
    this.set('_isAttached', true);
  }
  override detached() {
    this.set('_isAttached', false);
  }
  ready() {
    super.ready();
  }
  reload() {
    if (!this._debuggerDataEnabled) {
      // Check if the debugger plugin is enabled now.
      this._requestManager.request(getRouter().pluginsListing()).then(
        this._canceller.cancellable<string, void>((result) => {
          if (result.cancelled) {
            return;
          }
          if (result.value['debugger']) {
            // The debugger plugin is enabled. Request debugger-related
            // data. Perhaps the debugger plugin had been disabled
            // beforehand because no bad values (NaN, -/+ Inf) had been
            // found and muted_if_healthy had been on.
            this.set('_debuggerDataEnabled', true);
          }
        }),
      );
    }
  }
  _fit() {
    (this.$$('#graphboard') as any).fit();
  }
  _onDownloadImageRequested(event: CustomEvent) {
    (this.$$('#graphboard') as any).downloadAsImage(event.detail as string);
  }
  _getGraphDisplayClassName(_selectedFile: any, _datasets: any[]) {
    const isDataValid = _selectedFile || _datasets.length;
    return isDataValid ? '' : 'no-graph';
  }
  _runObserver = tf_storage.getStringObserver(RUN_STORAGE_KEY, {
    defaultValue: '',
    polymerProperty: 'run',
    useLocalStorage: false,
  });
  _fetchDataset() {
    return this._requestManager.request(getRouter().pluginRouteForSrc('graph_ascend', '/info'));
  }
  _fetchDebuggerNumericsAlerts() {
    return this._requestManager.request(getRouter().pluginRouteForSrc('debugger', '/numerics_alert_report'));
  }
  @observe('_isAttached')
  _maybeInitializeDashboard() {
    var isAttached = this._isAttached;
    if (this._initialized || !isAttached) {
      // Either this dashboard is already initialized ... or we are not yet ready to initialize.
      return;
    }
    this.set('_compatibilityProvider', new tf_graph_op.TpuCompatibilityProvider());
    // Set this to true so we only initialize once.
    this._initialized = true;
    this._fetchDataset().then((dataset) => {
      const runNames = Object.keys(dataset);
      // Transform raw data into UI friendly data.
      this._datasets = runNames.sort(vz_sorting.compareTagNames).map((runName) => {
        const runData = dataset[runName];
        const tagNames = Object.keys(runData.tags).sort(vz_sorting.compareTagNames);
        const tags = tagNames
          .map((name) => runData.tags[name])
          .map(({ tag, conceptual_graph, op_graph, profile }) => ({
            tag,
            displayName: tag,
            conceptualGraph: conceptual_graph,
            opGraph: op_graph,
            profile,
          }));
        // Translate a run-wide GraphDef into specially named (without a tag) op graph
        // to abstract the difference between run_graph vs. op_graph from other
        // components.
        const tagsWithV1Graph = runData.run_graph
          ? [
              {
                tag: null,
                displayName: 'Default',
                conceptualGraph: false,
                opGraph: true,
                profile: false,
              },
              ...tags,
            ]
          : tags;
        return { name: runName, tags: tagsWithV1Graph };
      });
      this._datasetsFetched = true;
    });
  }
  @observe('_datasetsFetched', '_datasets', 'run')
  _determineSelectedDataset() {
    var datasetsFetched = this._datasetsFetched;
    var datasets = this._datasets;
    var run = this.run;
    // By default, load the first dataset.
    if (!run) {
      // By default, load the first dataset.
      this.set('_selectedDataset', 0);
      return;
    }
    // If the URL specifies a dataset, load it.
    const dataset = datasets.findIndex((d) => d.name === run);
    if (dataset === -1) {
      if (datasetsFetched) {
        // Tell the user if the dataset cannot be found to avoid misleading
        // the user.
        const dialog = this.$$('#error-dialog') as any;
        dialog.textContent = `No dataset named "${run}" could be found.`;
        dialog.open();
      }
      return;
    }
    this.set('_selectedDataset', dataset);
  }
  @observe('_datasetsFetched', '_datasets', '_selectedDataset')
  _updateSelectedDatasetName() {
    var datasetsFetched = this._datasetsFetched;
    var datasets = this._datasets;
    var selectedDataset = this._selectedDataset;
    if (!datasetsFetched) return;
    // Cannot update `run` to update the hash in case datasets for graph is empty.
    if (datasets.length <= selectedDataset) return;
    this.set('run', datasets[selectedDataset].name);
  }
  _datasetsState(datasetsFetched, datasets, state) {
    if (!datasetsFetched) return state === 'NOT_LOADED';
    if (!datasets || !datasets.length) return state === 'EMPTY';
    return state === 'PRESENT';
  }
  _renderHierarchyChanged(renderHierarchy) {
    // Reload any data on the graph when the render hierarchy (which determines which nodes are
    // rendered) changes.
    this.reload();
  }
}
