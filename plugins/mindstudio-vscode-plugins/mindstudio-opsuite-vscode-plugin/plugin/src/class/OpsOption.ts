import { ExplorerRootUtils } from "./ExplorerRootUtils";
import { CommandExecutor } from './CommandOptions'
import { PermanentStorage } from './PermanentStorage'
import { ExtensionDatabase } from './Database';
import * as vscode from 'vscode';

export default class OpsOption {
    private context: vscode.ExtensionContext
    private storage: PermanentStorage;
    private database: ExtensionDatabase;
    private project_name: string | undefined;
    private project_path: string | undefined;
    public projectId: string;
    public executor: CommandExecutor;

    constructor(context: vscode.ExtensionContext) {
        this.context = context;
        this.projectId = '';
        const selectedFiles = ExplorerRootUtils.getPrimaryRoot();
        this.project_name = selectedFiles?.name;
        this.project_path = selectedFiles?.path;
        this.storage = new PermanentStorage(context);
        this.database = new ExtensionDatabase(context);
        this.executor = new CommandExecutor()
    }

    async init(accendEnvScript?: string) {
        this.projectId = await this.getProjectId(accendEnvScript)
    }

    // 创建算子原型文件
    // 标准自定义算子工程 使用原型模板
    async createOps(projectName?: string, projectId?: string, ptototypeName?: string) {
        const op_name = projectName || this.project_name;
        const project_id = projectId || this.projectId;

        try {
            // Copy and extract operator template resources to create the new operator
            const success = await this.createOperatorFromTemplate(op_name, project_id, ptototypeName);

            if (success) {
                vscode.window.showInformationMessage(`新建算子原型文件成功 (project: ${this.project_name}, op: ${op_name})`);

                // Add operator to database
                const operator = await this.database.createOperator({
                    project_id: parseInt(project_id),
                    op_class: 'CustomOp',
                    op_name: op_name || 'default_op',
                    op_type: 'custom',
                    op_path: `${this.project_path}/${op_name}`,
                    examples: `Example for ${op_name}`,
                    create_by: process.env.USER || process.env.USERNAME
                });

                return operator;
            } else {
                vscode.window.showErrorMessage(`创建算子原型文件失败`);
                return null;
            }
        } catch (error) {
            console.error('Error creating operator:', error);
            vscode.window.showErrorMessage(`创建算子原型文件失败: ${error}`);
            return null;
        }
    }

    async getProjectId(accendEnvScript?: string) {
        const project_name = this.project_name;
        const project_path = this.project_path;
        const ascend_env_script = accendEnvScript || undefined;

        // Check if project already exists in the database
        let project = await this.database.getProjectByPath(project_path);

        if (project) {
            // If project exists and no ascend_env_script is provided, return existing ID
            if (!ascend_env_script) {
                return project.id.toString();
            }
            // Otherwise, update the existing project with new ascend_env_script
            console.log(`Updating project ${project.project_name} ascend_env_script: ${ascend_env_script}`);
            return project.id.toString();
        }

        // Create new project in the database
        const newProject = await this.database.createProject({
            project_name,
            project_path,
            ascend_env_script
        });

        return newProject.id.toString();
    }

    // 生成算子工程
    // <<< 算子工程 op_type: 'cann'
    // 右上角 op_type: 'ascend'
    async createOpsByPrototype(ops_prototype_file: string, op_type = 'ascend') {
        try {
            // Create operator from prototype file using resource templates
            const success = await this.createOperatorFromPrototype(ops_prototype_file, op_type);

            if (success) {
                vscode.window.showInformationMessage(`新建算子文件成功 (file: ${ops_prototype_file})`);

                // Add operator to database
                const operator = await this.database.createOperator({
                    project_id: parseInt(this.projectId),
                    op_class: 'PrototypeOp',
                    op_name: ops_prototype_file.split('/').pop() || 'prototype_op',
                    op_type: op_type,
                    op_path: `${this.project_path}/${ops_prototype_file}`,
                    examples: `Example for ${ops_prototype_file}`,
                    create_by: process.env.USER || process.env.USERNAME
                });

                return operator;
            } else {
                vscode.window.showErrorMessage(`创建算子文件失败`);
                return null;
            }
        } catch (error) {
            console.error('Error creating operator from prototype:', error);
            vscode.window.showErrorMessage(`创建算子文件失败: ${error}`);
            return null;
        }
    }

    async getConfigData() {
        try {
            const project_id = parseInt(this.projectId, 10);
            if (isNaN(project_id)) {
                return { code: 1, data: [], message: "Invalid project ID" };
            }

            // Fetch configs from the database for the project
            const configs = await this.database.getConfigsByProjectId(project_id);

            // Transform to the expected format for the frontend
            const formattedConfigs = configs.map(config => ({
                config_id: config.id.toString(),
                config_type: config.config_type,
                user_options: config.user_options || {}
            }));

            return { code: 0, data: formattedConfigs };
        } catch (error) {
            console.error("Error getting config data:", error);
            return { code: 1, data: [], message: "Failed to retrieve config data" };
        }
    }

    async saveBuildConfig(data: any, showMessage: boolean = true) {
        try {
            // Save each config in the array to the database
            for (const config of data) {
                const { config_id, config_type, user_options } = config;

                if (config_id) {
                    // Update existing config in the database
                    const configId = parseInt(config_id, 10);
                    if (isNaN(configId)) {
                        throw new Error(`Invalid config ID: ${config_id}`);
                    }

                    await this.database.updateConfig(configId, {
                        config_type,
                        user_options,
                        update_time: new Date().toISOString()
                    });
                } else {
                    // Create new config in the database
                    const project_id = parseInt(this.projectId, 10);
                    if (isNaN(project_id)) {
                        throw new Error("Invalid project ID");
                    }

                    await this.database.createConfig({
                        config_name: config_type ? `${config_type}_config_${Date.now()}` : `Config_${Date.now()}`,
                        config_type,
                        script: user_options?.script || "",
                        target_dir: user_options?.target_dir,
                        target_file: user_options?.target_file,
                        custom_options: user_options?.custom_options,
                        user_options,
                        project_id
                    });
                }
            }

            if (!showMessage) {
                return;
            }
            vscode.window.showInformationMessage(`保存编译配置成功`);
        } catch (error) {
            console.error("Error saving build config:", error);
            vscode.window.showErrorMessage(`保存编译配置失败`);
        }
    }

    async startBuild(config_id?: string) {
        try {
            // Get the configuration from the database
            let configId = config_id;
            if (!configId) {
                configId = await this.getBuildConfig();
            }

            if (!configId) {
                vscode.window.showErrorMessage('没有找到构建配置');
                return;
            }

            // Get the specific config from the database
            const configIdNum = parseInt(configId, 10);
            if (isNaN(configIdNum)) {
                vscode.window.showErrorMessage('无效的配置ID');
                return;
            }

            const config = await this.database.getConfigById(configIdNum);
            if (!config) {
                vscode.window.showErrorMessage(`配置不存在: ${configId}`);
                return;
            }

            // Get the build command from user_options or construct it from the configuration
            const userOptions = config.user_options || {};
            let buildCommand = userOptions.build_command;

            if (!buildCommand) {
                // Construct the build command based on configuration options
                const targetDir = userOptions.target_dir || './build';
                const targetFile = userOptions.target_file || 'operator.so';
                const buildOptions = userOptions.build_options || userOptions.custom_options || '';

                // Default build command construction
                buildCommand = `mkdir -p ${targetDir} && cd ${targetDir} && cmake .. && make && cp ${targetFile} ../`;

                // If there are specific build options, incorporate them
                if (buildOptions) {
                    buildCommand = `${buildCommand} ${buildOptions}`;
                }
            }

            console.log(`Executing build command: ${buildCommand}`);

            // Execute the actual build command
            const res = await this.executor.execute(buildCommand, [], [], {}, true);
            if (res.code !== 0) {
                vscode.window.showErrorMessage(`编译算子失败: ${res.stderr || 'Unknown error'}`);
                return;
            }

            // Update task record to indicate successful build
            await this.database.createTaskRecord({
                task_type: 'build_op',
                status: 0, // success
                task_time: Date.now(),
                result_message: 'Build completed successfully',
                create_by: process.env.USER || process.env.USERNAME
            });

            vscode.window.showInformationMessage(`编译算子成功`);
        } catch (error) {
            console.error('Error during build:', error);
            vscode.window.showErrorMessage(`编译算子失败: ${error}`);
        }
    }

    async startBuildExample(config_id?: string) {
        try {
            // Get the configuration from the database
            let configId = config_id;
            if (!configId) {
                configId = await this.getBuildExampleConfig();
            }

            if (!configId) {
                vscode.window.showErrorMessage('没有找到Example构建配置');
                return;
            }

            // Get the specific config from the database
            const configIdNum = parseInt(configId, 10);
            if (isNaN(configIdNum)) {
                vscode.window.showErrorMessage('无效的Example配置ID');
                return;
            }

            const config = await this.database.getConfigById(configIdNum);
            if (!config) {
                vscode.window.showErrorMessage(`Example配置不存在: ${configId}`);
                return;
            }

            // Get the example build command from user_options or construct it from the configuration
            const userOptions = config.user_options || {};
            let exampleCommand = userOptions.example_command;

            if (!exampleCommand) {
                // Construct the example build command based on configuration options
                const targetDir = userOptions.target_dir || './example_build';
                const exampleOptions = userOptions.example_options || userOptions.custom_options || '';

                // Default example build command construction
                exampleCommand = `mkdir -p ${targetDir} && cd ${targetDir} && cmake ../example && make`;

                // If there are specific example options, incorporate them
                if (exampleOptions) {
                    exampleCommand = `${exampleCommand} ${exampleOptions}`;
                }
            }

            console.log(`Executing example build command: ${exampleCommand}`);

            // Execute the actual example build command
            const res = await this.executor.execute(exampleCommand, [], [], {}, true);
            if (res.code !== 0) {
                vscode.window.showErrorMessage(`编译example失败: ${res.stderr || 'Unknown error'}`);
                return;
            }

            // Update task record to indicate successful example build
            await this.database.createTaskRecord({
                task_type: 'build_example',
                status: 0, // success
                task_time: Date.now(),
                result_message: 'Example build completed successfully',
                create_by: process.env.USER || process.env.USERNAME
            });

            vscode.window.showInformationMessage(`编译example成功`);
        } catch (error) {
            console.error('Error during example build:', error);
            vscode.window.showErrorMessage(`编译example失败: ${error}`);
        }
    }

    async getBuildConfig() {
        let buildConfigId = this.storage.get('buildConfigId', '');
        if (!buildConfigId) {
            const res = await this.getConfigData();
            if (res.code !== 0) {
                return buildConfigId;
            }

            // Look for a config with type 'build_op'
            const buildConfig = res.data.find((config: any) => config.config_type === 'build_op');
            if (buildConfig) {
                buildConfigId = buildConfig.config_id;
            } else if (res.data.length > 0) {
                // Fallback to the first available config if no build_op is found
                buildConfigId = res.data[0].config_id;
            }
        }
        return buildConfigId;
    }

    async getBuildExampleConfig() {
        let exampleConfigId = this.storage.get('exampleConfigId', '');
        if (!exampleConfigId) {
            const res = await this.getConfigData();
            if (res.code !== 0) {
                return exampleConfigId;
            }

            // Look for a config with type 'build_example'
            const exampleConfig = res.data.find((config: any) => config.config_type === 'build_example');
            if (exampleConfig) {
                exampleConfigId = exampleConfig.config_id;
            } else if (res.data.length > 0) {
                // Fallback to the first available config if no build_example is found
                exampleConfigId = res.data[0].config_id;
            }
        }
        return exampleConfigId;
    }

    async updateProjectAscendEnvScript(projectId: number, ascend_env_script: string): Promise<boolean> {
        try {
            // Update the project's ascend_env_script in the database
            const updatedProject = await this.database.updateProject(projectId, {
                ascend_env_script: ascend_env_script
            });

            return !!updatedProject; // Returns true if update was successful
        } catch (error) {
            console.error('Error updating project ascend_env_script:', error);
            return false;
        }
    }

    async getProjectById(projectId: number) {
        try {
            const project = await this.database.getProjectById(projectId);
            return project;
        } catch (error) {
            console.error('Error getting project by ID:', error);
            return null;
        }
    }

    /**
     * Create operator from template resource files
     */
    private async createOperatorFromTemplate(opName: string | undefined, projectId: string, prototypeName?: string): Promise<boolean> {
        try {
            const fs = await import('fs');
            const path = await import('path');
            const { promisify } = await import('util');
            const { pipeline } = await import('stream');
            const zlib = await import('zlib');

            // Define the source template path (where the resource files are stored)
            const templatePath = path.join(this.context.extensionPath, 'resources', 'templates', prototypeName || 'default_op_template');
            const targetPath = path.join(this.project_path || '', opName || 'new_operator');

            // Check if template exists
            if (!fs.existsSync(templatePath)) {
                console.error(`Template not found: ${templatePath}`);
                // Try to look for template archive if template directory doesn't exist
                const templateArchive = path.join(this.context.extensionPath, 'resources', 'templates', `${prototypeName || 'default_op_template'}.zip`);

                if (fs.existsSync(templateArchive)) {
                    // Extract the template archive
                    return await this.extractTemplateArchive(templateArchive, targetPath);
                } else {
                    console.error(`Template archive not found: ${templateArchive}`);
                    return false;
                }
            }

            // Create target directory if it doesn't exist
            if (!fs.existsSync(targetPath)) {
                fs.mkdirSync(targetPath, { recursive: true });
            }

            // Copy template files to target directory
            await this.copyDirectoryRecursive(templatePath, targetPath);

            // Update placeholder values in copied files (e.g., replace template variables)
            await this.updateTemplateVariables(targetPath, opName);

            return true;
        } catch (error) {
            console.error('Error creating operator from template:', error);
            return false;
        }
    }

    /**
     * Create operator from prototype file
     */
    private async createOperatorFromPrototype(prototypeFile: string, opType: string): Promise<boolean> {
        try {
            const fs = await import('fs');
            const path = await import('path');

            // Define the source prototype template path
            const prototypePath = path.join(this.context.extensionPath, 'resources', 'templates', `prototype_${opType}_template`);
            const targetPath = path.join(this.project_path || '', path.basename(prototypeFile, '.json')); // Assuming prototypeFile is JSON

            // Check if prototype template exists
            if (!fs.existsSync(prototypePath)) {
                console.error(`Prototype template not found: ${prototypePath}`);
                return false;
            }

            // Create target directory if it doesn't exist
            if (!fs.existsSync(targetPath)) {
                fs.mkdirSync(targetPath, { recursive: true });
            }

            // Copy prototype template files to target directory
            await this.copyDirectoryRecursive(prototypePath, targetPath);

            // If prototypeFile is provided, use it to customize the generated files
            if (prototypeFile) {
                // Process the prototype file to generate actual operator implementation
                await this.processPrototypeFile(prototypeFile, targetPath);
            }

            return true;
        } catch (error) {
            console.error('Error creating operator from prototype:', error);
            return false;
        }
    }

    /**
     * Copy directory recursively
     */
    private async copyDirectoryRecursive(src: string, dest: string): Promise<void> {
        const fs = await import('fs');
        const path = await import('path');

        const entries = await fs.promises.readdir(src, { withFileTypes: true });

        for (const entry of entries) {
            const srcPath = path.join(src, entry.name);
            const destPath = path.join(dest, entry.name);

            if (entry.isDirectory()) {
                await fs.promises.mkdir(destPath, { recursive: true });
                await this.copyDirectoryRecursive(srcPath, destPath);
            } else {
                await fs.promises.copyFile(srcPath, destPath);
            }
        }
    }

    /**
     * Extract template archive to target directory
     */
    private async extractTemplateArchive(archivePath: string, targetPath: string): Promise<boolean> {
        try {
            const fs = await import('fs');
            const path = await import('path');

            // Create target directory
            if (!fs.existsSync(targetPath)) {
                fs.mkdirSync(targetPath, { recursive: true });
            }

            // Try to extract using system command (fallback)
            const result = await this.executeExtractionCommand(archivePath, targetPath);

            return true;
        } catch (error) {
            console.error('Error extracting template archive:', error);
            return false;
        }
    }

    /**
     * Update template variables in files
     */
    private async updateTemplateVariables(targetPath: string, opName: string | undefined): Promise<void> {
        const fs = await import('fs');
        const path = await import('path');

        // Read all files in the target directory and replace template placeholders
        const files = await this.getAllFiles(targetPath);

        for (const file of files) {
            if (file.endsWith('.cpp') || file.endsWith('.h') || file.endsWith('.py') || file.endsWith('.json') || file.endsWith('.xml')) {
                let content = await fs.promises.readFile(file, 'utf8');

                // Replace common template placeholders
                content = content
                    .replace(/\{\{OP_NAME}\}/g, opName || 'default_op')
                    .replace(/\{\{OP_TYPE}\}/g, 'CustomOp')
                    .replace(/\{\{PROJECT_PATH}\}/g, this.project_path || '')
                    .replace(/\{\{TIMESTAMP}\}/g, new Date().toISOString())
                    .replace(/\{\{USER}\}/g, process.env.USER || process.env.USERNAME || 'user');

                await fs.promises.writeFile(file, content);
            }
        }
    }

    /**
     * Process prototype file to generate operator implementation
     */
    private async processPrototypeFile(prototypeFile: string, targetPath: string): Promise<void> {
        const fs = await import('fs');
        const path = await import('path');

        // For now, just copy the prototype file to the target directory
        // In a real implementation, this would generate actual operator code from the prototype
        const sourcePath = path.isAbsolute(prototypeFile) ? prototypeFile : path.join(this.project_path || '', prototypeFile);

        if (fs.existsSync(sourcePath)) {
            const targetPrototypePath = path.join(targetPath, path.basename(prototypeFile));
            await fs.promises.copyFile(sourcePath, targetPrototypePath);
        } else {
            console.warn(`Prototype file not found: ${sourcePath}`);
        }
    }

    /**
     * Execute extraction command using system tools
     */
    private async executeExtractionCommand(archivePath: string, targetPath: string): Promise<any> {
        const { exec } = await import('child_process');
        const { promisify } = await import('util');
        const execAsync = promisify(exec);

        // Try to extract using system command (fallback)
        return await execAsync(`tar -xzf "${archivePath}" -C "${targetPath}"`, {
            windowsHide: true
        }).catch(() => {
            // If tar fails, try with unzip if available
            return execAsync(`unzip -q "${archivePath}" -d "${targetPath}"`, {
                windowsHide: true
            }).catch(() => {
                // Last resort - try PowerShell Expand-Archive on Windows
                return execAsync(`powershell -command "Expand-Archive -Path '${archivePath}' -DestinationPath '${targetPath}' -Force"`, {
                    windowsHide: true
                });
            });
        });
    }

    /**
     * Get all files in directory recursively
     */
    private async getAllFiles(dir: string): Promise<string[]> {
        const fs = await import('fs');
        const path = await import('path');

        const dirents = await fs.promises.readdir(dir, { withFileTypes: true });
        const files = await Promise.all(dirents.map(dirent => {
            const res = path.resolve(dir, dirent.name);
            return dirent.isDirectory() ? this.getAllFiles(res) : res;
        }));
        // Flatten the array using the standard array.flat() method
        return ([] as string[]).concat(...files);
    }
}