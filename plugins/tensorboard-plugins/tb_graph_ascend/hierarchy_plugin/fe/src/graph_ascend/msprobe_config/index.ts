/* Copyright (c) 2025, Huawei Technologies.
 * All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0  (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
import { customElement, observe, property } from '@polymer/decorators';
import { PolymerElement, html } from '@polymer/polymer';
import '@vaadin/confirm-dialog'

@customElement('msprobe-config')
class MsprobeConfig extends PolymerElement {
    static get template(): HTMLTemplateElement {
        return html`
      <style>

      </style>
        <vaadin-confirm-dialog
          id="safe-dialog"
          header="您尝试访问的文件或路径未通过系统的安全校验"
          opened="[[safeDialogOpened]]"
        >
            <div class='file-list-error'>
                <p> <vaadin-icon id="safe-warning" icon="vaadin:warning"></vaadin-icon>构建模式</p>
                <div>非授权路径访问可能存在信息泄露和文件内容篡改。 文件过大或格式异常，可能导致性能问题或服务中断。路径中存在软链接或权限不当，可能存在越权访问和数据篡改风险。</div>
                <P>继续操作将由您自行承担相关后果。如非明确知晓风险，请取消操作并联系管理员处理。</p>
            </div>
        </vaadin-confirm-dialog>
    `;
    }

    @property({ type: Boolean })
    safeDialogOpened: boolean = true;
}
