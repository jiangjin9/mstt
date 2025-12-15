/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import * as path from 'path';
import * as vscode from 'vscode';
import * as os from 'os';
import { RemoteServerOpener } from './RemoteServerOpener'
import RemoteServer from './RemoteServer'
import DirectoryZipper from './DirectoryZipper'
import packageJson from '../../../package.json'
import { CommandExecutor } from './CommandOptions'
import { ServerInfoUtil } from './ServerInfoUtil';
import OpsOption from './OpsOption'


const tempObj = { currentActiveConfig: '' }

export interface messageItem {
    command: string;
    callback: Function
}

const webviewMessageList: messageItem[] = [
    {
        command: 'alert',
        callback: (message: any) => vscode.window.showErrorMessage(message.text)
    },
    {
        command: 'info',
        callback: (message: any) => vscode.window.showInformationMessage(message.text)
    },
    {
        command: 'loaded',
        callback: (message: any) => {
            if (message.status === 'success') {
            } else if (message.status === 'error') {
                vscode.window.showWarningMessage(`Opsuite加载异常: ${message.message}`);
            }
        }
    },
    {
        command: 'vscodeStartLinkCreateOps',
        callback: async (message: any, that: any) => {
            console.log('message-------', message)
            if (!message.message.data) {
                vscode.commands.executeCommand('mindstudio-opsuite.createOps');
                return
            }
            // 开始传入
            const result = message.message.data
            async function createFile(result: { fileName: string; value: string }) {
                const workspaceFolders = vscode.workspace.workspaceFolders;
                if (!workspaceFolders) {
                    vscode.window.showErrorMessage('请先打开一个工作区');
                    return;
                }

                const workspacePath = workspaceFolders[0].uri;
                const filePath = vscode.Uri.joinPath(workspacePath, result.fileName);

                try {
                    // 检查文件是否存在
                    try {
                        await vscode.workspace.fs.stat(filePath);

                        // 询问是否覆盖
                        const choice = await vscode.window.showWarningMessage(
                            `文件 ${result.fileName} 已存在，是否覆盖？`,
                            { modal: true },
                            '覆盖',
                            '取消'
                        );

                        if (choice !== '覆盖') {
                            return;
                        }
                    } catch {
                        // 文件不存在，继续
                    }

                    // 写入文件
                    await vscode.workspace.fs.writeFile(
                        filePath,
                        new TextEncoder().encode(result.value)
                    );

                    vscode.window.showInformationMessage(`文件 ${result.fileName} 创建成功`);

                    // 可选：格式化JSON
                    try {
                        const formattedValue = JSON.stringify(JSON.parse(result.value), null, 2);
                        await vscode.workspace.fs.writeFile(
                            filePath,
                            new TextEncoder().encode(formattedValue)
                        );
                    } catch {
                        // 如果不是有效的JSON，保持原样
                    }

                } catch (error: any) {
                    vscode.window.showErrorMessage(`创建文件失败: ${error.message}`);
                }
            }
            createFile(result);
        }
    },
    {
        command: 'openLinkWebviewPanel',
        callback: (message: any, that: any) => {
            vscode.commands.executeCommand('mindstudio-opsuite.open');
        }
    },
    {
        command: 'vscodeGetssh',
        callback: (message: any, that: any) => {
            if (!that.panel) {
                return;
            }
            that.panel.webview.postMessage({
                command: 'iframeSetSSHData',
                data: that.sshData
            });

            that.panel.webview.postMessage({
                command: 'iframeGetDisposed',
                data: that.isRemote
            });
        }
    },
    {
        command: 'vscodeGetProjectId',
        callback: async (message: any, that: any) => {
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            that.panel.webview.postMessage({
                command: 'iframeSetProjectId',
                data: opsOption.projectId
            });
        }
    },
    {
        command: 'vscodeGetBuildConfig',
        callback: async (message: any, that: any) => {
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            const configData = await opsOption.getConfigData()
            that.panel.webview.postMessage({
                command: 'iframeSetBuildConfigItem',
                data: JSON.stringify(configData.data)
            });
        }
    },
    {
        command: 'vscodeSaveBuildConfig',
        callback: async (msg: any, that: any) => {
            const data = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            await opsOption.saveBuildConfig(data)
            const configData = await opsOption.getConfigData()
            that.panel.webview.postMessage({
                command: 'iframeSetBuildConfigItem',
                data: JSON.stringify(configData.data)
            });
        }
    },
    {
        command: 'vscodeSaveAndStartBuild',
        callback: async (msg: any, that: any) => {
            const data = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            await opsOption.saveBuildConfig(data, false)
            const configData = await opsOption.getConfigData()
            that.panel.webview.postMessage({
                command: 'iframeSetBuildConfigItem',
                data: JSON.stringify(configData.data)
            });
            const config_id = data.find((v: any) => v.config_type === "build_op").config_id
            await opsOption.startBuild(config_id)
        }
    },
    {
        command: 'vscodeSaveAndStartBuildExample',
        callback: async (msg: any, that: any) => {
            const data = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            await opsOption.saveBuildConfig(data, false)
            const config_id = data.find((v: any) => v.config_type === "build_example").config_id
            await opsOption.startBuildExample(config_id)
        }
    },
    {
        command: 'vscodeGetProjectIdBoard',
        callback: async (message: any, that: any) => {
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            that._view.webview.postMessage({
                command: 'iframeSetProjectId',
                data: opsOption.projectId
            });
        }
    },
    {
        command: 'vscodeGetBuildConfigBoard',
        callback: async (message: any, that: any) => {
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            const configData = await opsOption.getConfigData()
            that._view.webview.postMessage({
                command: 'iframeSetBuildConfigItem',
                data: JSON.stringify(configData.data)
            });
        }
    },
    {
        command: 'vscodeSshValidate',
        callback: async (msg: any, that: any) => {
            const message = msg.message;
            const remoteOpener: RemoteServerOpener = new RemoteServerOpener();
            const isConnected = await remoteOpener.testConnection(message)
            that.panel.webview.postMessage({
                command: 'iframeSshValidateEnd',
                data: {
                    isConnected
                }
            });
        }
    },
    {
        command: 'vscodeUpdateLocalData',
        callback: async (msg: any, that: any) => {
            const message = msg.message;
            that.storage.set(message.key, message.value)
        }
    },
    {
        command: 'vscodeInstallServer',
        callback: async (msg: any, that: any) => {
            const message = msg.message;
            // In the new architecture, we don't install or start a backend server
            // All operations happen directly in the extension
            console.log('Skipping server installation in new frontend-only architecture');

            // Simulate the server installation process to maintain UI flow
            that.panel.webview.postMessage({
                command: 'iframeSetSSHLoading',
                data: 20
            });

            // Simulate processing steps
            setTimeout(() => {
                that.panel.webview.postMessage({
                    command: 'iframeSetSSHLoading',
                    data: 50
                });
            }, 200);

            setTimeout(() => {
                that.panel.webview.postMessage({
                    command: 'iframeSetSSHLoading',
                    data: 80
                });
            }, 400);

            setTimeout(() => {
                that.panel.webview.postMessage({
                    command: 'iframeSetSSHLoading',
                    data: 90
                });
            }, 600);

            setTimeout(() => {
                that.panel.webview.postMessage({
                    command: 'iframeSetSSHLoading',
                    data: 100
                });
            }, 800);

            // Notify that installation is complete (simulated)
            setTimeout(() => {
                that.panel.webview.postMessage({
                    command: 'iframePluginInstallEnd',
                });
            }, 1000);
        }
    },
    {
        command: 'vscodeCreatedProject',
        callback: async (msg: any, that: any) => {
            const message = msg.message.data;
            // In the new architecture, we don't need to install or start backend services
            // All operations happen directly in the extension with local database

            // Create project using the local database operations
            const opsOption = new OpsOption(that.context);
            await opsOption.init(message.projectSH);

            // Create the project directory
            const executor = new CommandExecutor();
            await executor.execute(`mkdir  ${message.projectPath}/${message.projectName}`, ['File exists'])
            await executor.execute(`chmod +x ${message.projectSH}`);
            await executor.execute(`${message.projectSH}`);

            // Handle project creation based on environment (local vs remote)
            if (that.isRemote) {
                console.log('Server execution');
                await vscode.commands.executeCommand('revealInExplorer', vscode.Uri.file(`${message.projectPath}/${message.projectName}`))
                const sshConfigName = `${ServerInfoUtil.getUsername()}@${ServerInfoUtil.getPrimaryIP()}`;
                const remoteUri = vscode.Uri.parse(`vscode-remote://ssh-remote+${sshConfigName}${message.projectPath}/${message.projectName}`);
                await vscode.commands.executeCommand('vscode.openFolder', remoteUri, {
                    forceNewWindow: true
                });
            } else {
                console.log('Local execution')
                const remoteOpener: RemoteServerOpener = new RemoteServerOpener();
                remoteOpener.open({ ...message, remotePath: `${message.projectPath}/${message.projectName}` })
            }


        }
    },
    {
        command: 'vscodeSetActiveConfig',
        callback: async (msg: any, that: any) => {
            tempObj.currentActiveConfig = msg.message.data
        }
    },
    {
        command: 'vscodeOpenConfig',
        callback: async (msg: any, that: any) => {
            tempObj.currentActiveConfig = msg.message.data
            await vscode.commands.executeCommand('mindstudio-opsuite.config')
        }
    },
    {
        command: 'vscodeGetActiveConfig',
        callback: async (message: any, that: any) => {
            that.panel.webview.postMessage({
                command: 'getActiveConfig',
                data: tempObj.currentActiveConfig
            });
        }
    },
    {
        command: 'vscodeBuildOp',
        callback: async (msg: any, that: any) => {
            const data = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            await opsOption.startBuild(data)
        }
    },
    {
        command: 'vscodeBuildExample',
        callback: async (msg: any, that: any) => {
            const data = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            await opsOption.startBuildExample(data)
        }
    },
    {
        command: 'vscodeBuildCreateOps',
        callback: async (msg: any, that: any) => {
            const data = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();
            await opsOption.createOpsByPrototype('', data)
        }
    },
    {
        command: 'vscodeUpdateProjectSettings',
        callback: async (msg: any, that: any) => {
            const { projectId, ascend_env_script } = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();

            // Update the project's ascend_env_script in the database
            try {
                const success = await opsOption.updateProjectAscendEnvScript(parseInt(projectId), ascend_env_script);
                if (success) {
                    vscode.window.showInformationMessage('项目设置更新成功');
                } else {
                    vscode.window.showErrorMessage('项目设置更新失败');
                }
            } catch (error) {
                vscode.window.showErrorMessage(`项目设置更新失败: ${error}`);
                console.error('Error updating project settings:', error);
            }
        }
    },
    {
        command: 'vscodeGetProjectDetails',
        callback: async (msg: any, that: any) => {
            const { projectId } = msg.message.data;
            const opsOption = new OpsOption(that.context);
            await opsOption.init();

            try {
                const project = await opsOption.getProjectById(parseInt(projectId));
                if (project) {
                    that.panel.webview.postMessage({
                        command: 'iframeSetProjectDetails',
                        data: {
                            id: project.id,
                            project_name: project.project_name,
                            project_path: project.project_path,
                            ascend_env_script: project.ascend_env_script
                        }
                    });
                } else {
                    that.panel.webview.postMessage({
                        command: 'iframeSetProjectDetails',
                        data: null
                    });
                }
            } catch (error) {
                console.error('Error getting project details:', error);
                that.panel.webview.postMessage({
                    command: 'iframeSetProjectDetails',
                    data: null
                });
            }
        }
    },
    // Database operations
    {
        command: 'vscode_db_createProject',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.createProject(message.data);

                that.panel.webview.postMessage({
                    command: 'vscode_db_createProject_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error creating project:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_createProject_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_getProjectById',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.getProjectById(message.data.id);

                that.panel.webview.postMessage({
                    command: 'vscode_db_getProjectById_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error getting project by id:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_getProjectById_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_getProjectByPath',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.getProjectByPath(message.data.path);

                that.panel.webview.postMessage({
                    command: 'vscode_db_getProjectByPath_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error getting project by path:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_getProjectByPath_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_updateProject',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.updateProject(message.data.id, message.data.updates);

                that.panel.webview.postMessage({
                    command: 'vscode_db_updateProject_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error updating project:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_updateProject_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_deleteProject',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.deleteProject(message.data.id);

                that.panel.webview.postMessage({
                    command: 'vscode_db_deleteProject_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error deleting project:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_deleteProject_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_getAllProjects',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.getAllProjects();

                that.panel.webview.postMessage({
                    command: 'vscode_db_getAllProjects_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error getting all projects:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_getAllProjects_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_createConfig',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.createConfig(message.data);

                that.panel.webview.postMessage({
                    command: 'vscode_db_createConfig_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error creating config:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_createConfig_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_getConfigById',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.getConfigById(message.data.id);

                that.panel.webview.postMessage({
                    command: 'vscode_db_getConfigById_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error getting config by id:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_getConfigById_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_getConfigsByProjectId',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.getConfigsByProjectId(message.data.projectId);

                that.panel.webview.postMessage({
                    command: 'vscode_db_getConfigsByProjectId_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error getting configs by project id:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_getConfigsByProjectId_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_updateConfig',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.updateConfig(message.data.id, message.data.updates);

                that.panel.webview.postMessage({
                    command: 'vscode_db_updateConfig_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error updating config:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_updateConfig_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_deleteConfig',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.deleteConfig(message.data.id);

                that.panel.webview.postMessage({
                    command: 'vscode_db_deleteConfig_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error deleting config:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_deleteConfig_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_createOperator',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.createOperator(message.data);

                that.panel.webview.postMessage({
                    command: 'vscode_db_createOperator_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error creating operator:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_createOperator_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_getOperatorById',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.getOperatorById(message.data.id);

                that.panel.webview.postMessage({
                    command: 'vscode_db_getOperatorById_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error getting operator by id:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_getOperatorById_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_getOperatorsByProjectId',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.getOperatorsByProjectId(message.data.projectId);

                that.panel.webview.postMessage({
                    command: 'vscode_db_getOperatorsByProjectId_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error getting operators by project id:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_getOperatorsByProjectId_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_updateOperator',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.updateOperator(message.data.id, message.data.updates);

                that.panel.webview.postMessage({
                    command: 'vscode_db_updateOperator_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error updating operator:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_updateOperator_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_deleteOperator',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.deleteOperator(message.data.id);

                that.panel.webview.postMessage({
                    command: 'vscode_db_deleteOperator_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error deleting operator:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_deleteOperator_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_exportData',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                const result = await opsOption.database.exportData();

                that.panel.webview.postMessage({
                    command: 'vscode_db_exportData_response',
                    messageId: message.messageId,
                    success: true,
                    result: result
                });
            } catch (error) {
                console.error('Error exporting data:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_exportData_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    },
    {
        command: 'vscode_db_importData',
        callback: async (message: any, that: any) => {
            try {
                const opsOption = new OpsOption(that.context);
                await opsOption.init();

                await opsOption.database.importData(message.data.data);

                that.panel.webview.postMessage({
                    command: 'vscode_db_importData_response',
                    messageId: message.messageId,
                    success: true,
                    result: null
                });
            } catch (error) {
                console.error('Error importing data:', error);
                that.panel.webview.postMessage({
                    command: 'vscode_db_importData_response',
                    messageId: message.messageId,
                    success: false,
                    error: (error as Error).message
                });
            }
        }
    }
]

export default webviewMessageList;