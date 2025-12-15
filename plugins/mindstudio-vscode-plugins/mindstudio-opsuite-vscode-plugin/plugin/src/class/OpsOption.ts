import { ExplorerRootUtils } from "./ExplorerRootUtils";
import { CommandExecutor } from './CommandOptions'
import { PermanentStorage } from './PermanentStorage'
import { ExtensionDatabase } from './Database';
import * as vscode from 'vscode';

export default class OpsOption {
    private context: vscode.ExtensionContext
    private storage: PermanentStorage;
    private project_name: string | undefined;
    private project_path: string | undefined;
    public database: ExtensionDatabase;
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
    async createOpsPtototype(projectName?: string, projectId?: string, ptototypeName?: string) {
        const op_name = projectName || this.project_name;
        let project_id = projectId || this.projectId;

        // If project_id is not set, try to initialize it
        if (!project_id && this.project_path) {
            await this.init();
            project_id = this.projectId;
        }

        // Ensure project exists before creating an operator
        if (this.project_path) {
            await this.ensureProjectExists(this.project_path, this.project_name);
        }

        try {
            // Copy and extract operator template resources to create the new operator
            const success = await this.createOpsPtototypeFile(op_name, project_id, ptototypeName);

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

        try {
            // Check if project already exists in the database
            let project = await this.database.getProjectByPath(project_path);

            if (project) {
                if (!ascend_env_script) {
                    return project.id.toString();
                }
                // Update existing project with new ascend_env_script
                await this.database.updateProject(project.id, {
                    ascend_env_script: ascend_env_script,
                    update_time: new Date().toISOString()
                });
                console.log(`Updated project ${project.project_name} ascend_env_script: ${ascend_env_script}`);
                return project.id.toString();
            }

            // Validate project_path exists before creating the project
            if (!project_path) {
                throw new Error("Project path is required");
            }

            // Ensure the project directory and launch.json exist before creating the project
            await this.ensureLaunchJsonExists(project_path);

            // Create new project in the database
            const newProject = await this.database.createProject({
                project_name,
                project_path,
                ascend_env_script
            });

            return newProject.id.toString();
        } catch (error) {
            console.error('Error getting/creating project:', error);
            throw error; // Re-throw to be handled by caller
        }
    }

    /**
     * Ensures that .vscode/launch.json file exists in the project directory
     * If it doesn't exist, copies it from the extension's resources
     */
    async ensureLaunchJsonExists(projectPath: string | undefined): Promise<void> {
        if (!projectPath) {
            throw new Error("Project path is required");
        }

        try {
            const fs = await import('fs');
            const path = await import('path');

            // Convert to Path object equivalent
            const projectDir = path.resolve(projectPath);
            const vscodeDir = path.join(projectDir, '.vscode');
            const launchJsonPath = path.join(vscodeDir, 'launch.json');

            // Check if project directory exists
            if (!fs.existsSync(projectDir)) {
                console.log("Project directory does not exist");
                throw new Error("Project directory does not exist");
            }

            // Check if launch.json already exists
            if (fs.existsSync(launchJsonPath)) {
                console.log("✓ launch.json already exists: .vscode/launch.json");
                return;
            }

            // Try multiple possible locations for the resource file
            let resourceLaunchJsonPath = path.join(this.context.extensionPath, 'resources', 'launch.json');

            // Check if resource launch.json exists at primary location
            if (!fs.existsSync(resourceLaunchJsonPath)) {
                console.error("✗ Resource launch.json does not exist at expected locations:");
                return;
            }

            // Ensure .vscode directory exists
            if (!fs.existsSync(vscodeDir)) {
                fs.mkdirSync(vscodeDir, { recursive: true });
            }

            // Copy launch.json file
            fs.copyFileSync(resourceLaunchJsonPath, launchJsonPath);
            console.log(`✓ Successfully copied launch.json: ${resourceLaunchJsonPath} -> ${launchJsonPath}`);
        } catch (error) {
            console.error(`✗ Failed to ensure launch.json exists:`, error);
            throw new Error("Service error occurred when ensuring launch.json exists");
        }
    }

    // 生成算子工程
    // <<< 算子工程 op_type: 'cann'
    // 右上角 op_type: 'ascend'
    async createOpsByPrototype(ops_prototype_file: string, op_type = 'ascend') {
        // If project_id is not set, try to initialize it
        if (!this.projectId && this.project_path) {
            await this.init();
        }

        // Ensure project exists before creating an operator
        if (this.project_path) {
            await this.ensureProjectExists(this.project_path, this.project_name);
        }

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
            // Validate inputs
            if (!projectId || projectId <= 0) {
                throw new Error('Valid project ID is required');
            }
            if (!ascend_env_script) {
                throw new Error('Ascend environment script is required');
            }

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
            if (!projectId || projectId <= 0) {
                throw new Error('Valid project ID is required');
            }

            const project = await this.database.getProjectById(projectId);
            return project;
        } catch (error) {
            console.error('Error getting project by ID:', error);
            return null;
        }
    }

    // Get all operators for a project
    async getOps(projectId: number) {
        try {
            if (!projectId || projectId <= 0) {
                throw new Error('Valid project ID is required');
            }

            const opList = await this.database.getOperatorsByProjectId(projectId);
            return opList;
        } catch (error) {
            console.error('Error getting ops for project:', error);
            throw error;
        }
    }

    // Delete an operator by project_id and op_name
    async deleteOps(projectId: number, opName: string) {
        try {
            if (!projectId || projectId <= 0) {
                throw new Error('Valid project ID is required');
            }
            if (!opName) {
                throw new Error('Operator name is required');
            }

            // Find the operator by project_id and op_name
            const operators = await this.database.getOperatorsByProjectId(projectId);
            const operator = operators.find(op => op.op_name === opName);

            if (!operator) {
                throw new Error(`Operator ${opName} not found in project ${projectId}`);
            }

            // Delete the operator from the database
            const success = await this.database.deleteOperator(operator.id);
            if (!success) {
                throw new Error(`Failed to delete operator ${opName}`);
            }

            return 1; // Return count similar to Python implementation
        } catch (error) {
            console.error('Error deleting ops:', error);
            throw error;
        }
    }

    // Add an existing operator to the database
    async addExistOp(data: any) {
        try {
            // Validate required fields
            if (!data.project_id) {
                throw new Error('Project ID is required');
            }
            if (!data.op_class) {
                throw new Error('Operator class is required');
            }
            if (!data.op_name) {
                throw new Error('Operator name is required');
            }

            // Additional validation - check if operator already exists
            if (await this.isOpNameExist(data.project_id, data.op_name)) {
                throw new Error(`Operator name already exists: ${data.op_name}`);
            }

            // Create the operator in the database
            const newOp = await this.database.createOperator({
                project_id: data.project_id,
                op_class: data.op_class,
                op_name: data.op_name,
                op_type: data.op_type || 'custom',
                op_path: data.op_path || '',
                ascend_env_script: data.ascend_env_script,
                examples: data.examples || `Example for ${data.op_name}`,
                create_by: data.create_by || process.env.USER || process.env.USERNAME
            });

            // Generate default configurations for the new operator
            await this.generateOperatorConfigForOp(newOp);

            return newOp.id;
        } catch (error) {
            console.error('Error adding existing op:', error);
            throw error;
        }
    }

    // Helper: Check if operator name exists for a project
    async isOpNameExist(projectId: number, opName: string): Promise<boolean> {
        try {
            if (!projectId || !opName) {
                return false;
            }

            const operators = await this.database.getOperatorsByProjectId(projectId);
            return operators.some(op => op.op_name === opName);
        } catch (error) {
            console.error('Error checking if op name exists:', error);
            return false; // Return false in case of error to not block the process
        }
    }

    // Helper: Generate operator configurations for a specific operator
    private async generateOperatorConfigForOp(op: any) {
        try {
            // In the JavaScript implementation, we can't directly call the Python config registry
            // Instead, we'll create default configurations in the database
            const project = await this.database.getProjectById(op.project_id);
            if (!project) {
                throw new Error(`Project with id ${op.project_id} not found`);
            }

            // Create default build config
            await this.database.createConfig({
                config_name: `${op.op_name}_build_config`,
                config_type: 'build_op',
                script: '',
                target_dir: './build',
                target_file: `${op.op_name}.so`,
                custom_options: '',
                user_options: {
                    op_name: op.op_name,
                    build_command: `cd ${op.op_path || project.project_path} && make`,
                    build_options: ''
                },
                project_id: op.project_id,
                op: op.op_name
            });

            // Create default sanitizer config
            await this.database.createConfig({
                config_name: `${op.op_name}_sanitizer_config`,
                config_type: 'sanitizer',
                script: '',
                target_dir: './sanitizer_output',
                target_file: `${op.op_name}_sanitizer_result`,
                custom_options: '',
                user_options: {
                    op_name: op.op_name,
                    sanitizer_options: ''
                },
                project_id: op.project_id,
                op: op.op_name
            });

            // Create default opprof config
            await this.database.createConfig({
                config_name: `${op.op_name}_opprof_config`,
                config_type: 'opprof',
                script: '',
                target_dir: './opprof_output',
                target_file: `${op.op_name}_opprof_result`,
                custom_options: '',
                user_options: {
                    op_name: op.op_name,
                    analysis_type: 'performance'
                },
                project_id: op.project_id,
                op: op.op_name
            });
        } catch (error) {
            console.error('Error generating operator config:', error);
            throw error;
        }
    }

    /**
     * Create operator from template resource files
     */
    private async createOpsPtototypeFile(opName: string | undefined, projectId: string, prototypeName?: string): Promise<boolean> {
        try {
            const fs = await import('fs');
            const path = await import('path');

            // Define the source template path (where the resource files are stored)
            // This appears to be looking for JSON prototype files in the ops_prototype directory
            const templatePath = path.join(this.context.extensionPath, 'resources', 'ops_prototype', `${prototypeName || 'add_custom'}.json`);
            const targetPath = path.join(this.project_path || '', `${opName || 'default_op'}.json`);

            // Check if template exists
            if (!fs.existsSync(templatePath)) {
                console.error(`Template not found: ${templatePath}`);
                return false;
            }

            // Create target directory if it doesn't exist
            const targetDir = path.dirname(targetPath);
            if (!fs.existsSync(targetDir)) {
                fs.mkdirSync(targetDir, { recursive: true });
            }

            // For JSON prototype files, copy the single file directly instead of using directory copy
            fs.copyFileSync(templatePath, targetPath);

            // Update placeholder values in the copied file (e.g., replace template variables)
            await this.updatePrototypeJsonVariables(targetPath, opName || 'default_op');

            return true;
        } catch (error) {
            console.error('Error creating OpsPtototypeFile from template:', error);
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
            let templateName = 'hello_world'
            // If the opType is 'ascend' and the prototypeFile is a JSON file,
            // we should copy the prototype JSON file directly to the project
            let templatePath = path.join(this.context.extensionPath, 'resources', 'code_template', 'cann_template', `${templateName}.zip`);
            if (opType === 'ascend') {
                // For Ascend type with JSON prototype file, just copy the JSON file to project directory
                templateName = 'add_custom';
                const targetPath = path.join(this.project_path || '', path.basename(prototypeFile));
                templatePath = path.join(this.context.extensionPath, 'resources', 'code_template', 'ascend_template', `${templateName}.zip`);
            }
            const targetPath = path.join(this.project_path || '');

            // Check if prototype template (ZIP) exists
            if (!fs.existsSync(templatePath)) {
                console.error(`Prototype template not found: ${templatePath}`);
                return false;
            }

            // Create target directory if it doesn't exist
            if (!fs.existsSync(targetPath)) {
                fs.mkdirSync(targetPath, { recursive: true });
            }

            // Extract the ZIP file to target directory
            await this.extractZipFile(templatePath, targetPath);

            // If prototypeFile is provided, use it to customize the generated files
            if (prototypeFile) {
                // Process the prototype file to generate actual operator implementation
                await this.processPrototypeFile(prototypeFile, targetPath);
            }

            // Rename files and replace content placeholders
            const finalTargetName = path.basename(this.project_path || 'default_op');
            await this.renameFilesAndReplaceContent(targetPath, finalTargetName, templateName);

            return true;
        } catch (error) {
            console.error('Error creating operator from prototype:', error);
            return false;
        }
    }

    /**
     * Extract ZIP file to target directory using system command
     */
    private async extractZipFile(zipPath: string, targetPath: string): Promise<boolean> {
        try {
            const fs = await import('fs');
            const path = await import('path');

            // First create target directory if it doesn't exist
            if (!fs.existsSync(targetPath)) {
                fs.mkdirSync(targetPath, { recursive: true });
            }

            // Try to extract using system command (cross-platform)
            const result = await this.executeExtractionCommand(zipPath, targetPath);
            return result;
        } catch (error) {
            console.error('Error extracting ZIP file:', error);
            return false;
        }
    }

    /**
     * Rename files and replace placeholders in content
     */
    private async renameFilesAndReplaceContent(targetPath: string, newName: string, templateName: string): Promise<void> {
        const fs = await import('fs');
        const path = await import('path');

        const newNameCapitalized = this.capitalizeWords(newName);
        const templateNameCapitalized = this.capitalizeWords(templateName);

        // Walk through the target directory and process each file
        await this.walkAndReplace(targetPath, (filePath: string) => {
            // Replace content in file
            if (this.shouldProcessFile(filePath)) {
                let content = fs.readFileSync(filePath, 'utf-8');

                // Replace placeholders in content
                content = content.replace(new RegExp(templateName.toUpperCase(), 'g'), newName.toUpperCase());
                content = content.replace(new RegExp(templateNameCapitalized, 'g'), newNameCapitalized);
                content = content.replace(new RegExp(templateName, 'g'), newName);

                fs.writeFileSync(filePath, content, 'utf-8');
            }

            // Rename file if it contains the template name
            const dir = path.dirname(filePath);
            const base = path.basename(filePath);
            if (base.includes(templateName)) {
                const newBase = base.replace(new RegExp(templateName, 'g'), newName);
                const newPath = path.join(dir, newBase);
                fs.renameSync(filePath, newPath);
            }
        });
    }

    /**
     * Capitalize words in a string (e.g., "add_custom" -> "AddCustom")
     */
    private capitalizeWords(str: string): string {
        return str.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join('');
    }

    /**
     * Walk through directory and apply function to each file
     */
    private async walkAndReplace(dir: string, fileFn: (filePath: string) => void): Promise<void> {
        const fs = await import('fs');
        const path = await import('path');

        const dirents = await fs.promises.readdir(dir, { withFileTypes: true });

        for (const dirent of dirents) {
            const res = path.resolve(dir, dirent.name);
            if (dirent.isDirectory()) {
                await this.walkAndReplace(res, fileFn);
            } else {
                fileFn(res);
            }
        }
    }

    /**
     * Check if file should be processed (not binary files like .pyc, .pyo)
     */
    private shouldProcessFile(filePath: string): boolean {
        const ext = filePath.split('.').pop()!.toLowerCase();
        const skipExtensions = ['.pyc', '.pyo', '.zip', '.exe', '.dll', '.so', '.bin'];
        return !skipExtensions.includes('.' + ext);
    }

    /**
     * Ensures the project directory and launch.json file exist
     * If they don't exist, creates the project in the database and the directory structure
     */
    private async ensureProjectExists(projectPath: string, projectName?: string): Promise<void> {
        const fs = await import('fs');
        const path = await import('path');

        // Check if project directory exists
        if (!fs.existsSync(projectPath)) {
            console.log(`Project directory does not exist: ${projectPath}, creating it...`);
            fs.mkdirSync(projectPath, { recursive: true });
        }

        // Check if .vscode/launch.json exists
        const vscodeDir = path.join(projectPath, '.vscode');
        const launchJsonPath = path.join(vscodeDir, 'launch.json');

        if (!fs.existsSync(vscodeDir)) {
            fs.mkdirSync(vscodeDir, { recursive: true });
        }

        if (!fs.existsSync(launchJsonPath)) {
            // If launch.json doesn't exist, ensure it gets created by calling ensureLaunchJsonExists
            await this.ensureLaunchJsonExists(projectPath);
        }

        // Check if project exists in database, if not create it
        let project = await this.database.getProjectByPath(projectPath);
        if (!project && projectName) {
            console.log(`Project not found in database, creating project: ${projectName}`);
            // Create the project in the database
            await this.database.createProject({
                project_name: projectName,
                project_path: projectPath,
                ascend_env_script: undefined // Will be set later if needed
            });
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
     * Update prototype JSON variables in the file
     */
    private async updatePrototypeJsonVariables(filePath: string, opName: string): Promise<void> {
        const fs = await import('fs');

        try {
            // Read the JSON file
            let content = await fs.promises.readFile(filePath, 'utf8');

            // Parse as JSON to properly handle the structure
            let jsonData;
            try {
                jsonData = JSON.parse(content);
            } catch (e) {
                console.error(`Invalid JSON in file ${filePath}:`, e);
                // If JSON is invalid, treat as text file and do string replacements
                content = content
                    .replace(/\{\{OP_NAME}\}/g, opName)
                    .replace(/\{\{OP_TYPE}\}/g, 'CustomOp')
                    .replace(/\{\{PROJECT_PATH}\}/g, this.project_path || '')
                    .replace(/\{\{TIMESTAMP}\}/g, new Date().toISOString())
                    .replace(/\{\{USER}\}/g, process.env.USER || process.env.USERNAME || 'user');

                await fs.promises.writeFile(filePath, content);
                return;
            }

            // Process the JSON data to replace placeholders
            const processedData = this.replaceJsonPlaceholders(jsonData, opName);

            // Write the updated JSON back to the file
            await fs.promises.writeFile(filePath, JSON.stringify(processedData, null, 2));
        } catch (error) {
            console.error(`Error updating prototype JSON variables in ${filePath}:`, error);
            throw error;
        }
    }

    /**
     * Recursively replace placeholders in JSON data
     */
    private replaceJsonPlaceholders(data: any, opName: string): any {
        if (typeof data === 'string') {
            return data
                .replace(/\{\{OP_NAME}\}/g, opName)
                .replace(/\{\{OP_TYPE}\}/g, 'CustomOp')
                .replace(/\{\{PROJECT_PATH}\}/g, this.project_path || '')
                .replace(/\{\{TIMESTAMP}\}/g, new Date().toISOString())
                .replace(/\{\{USER}\}/g, process.env.USER || process.env.USERNAME || 'user');
        } else if (Array.isArray(data)) {
            return data.map(item => this.replaceJsonPlaceholders(item, opName));
        } else if (typeof data === 'object' && data !== null) {
            const result: any = {};
            for (const [key, value] of Object.entries(data)) {
                result[key] = this.replaceJsonPlaceholders(value, opName);
            }
            return result;
        }
        return data;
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

    // Get available prototype names
    async getAvailablePrototype(): Promise<string[]> {
        try {
            const fs = await import('fs');
            const path = await import('path');

            // Path to the ops_prototype resources directory in the extension
            const prototypeDir = path.join(this.context.extensionPath, 'resources', 'ops_prototype');

            if (!fs.existsSync(prototypeDir)) {
                console.error(`Prototype directory does not exist: ${prototypeDir}`);
                throw new Error('Resource directory for ops_prototypes does not exist');
            }

            // Get all JSON files in the directory
            const files = await fs.promises.readdir(prototypeDir);
            const prototypeFiles = files.filter(file => path.extname(file) === '.json');
            const prototypeNames = prototypeFiles.map(file => path.basename(file, '.json'));

            return prototypeNames;
        } catch (error) {
            console.error('Error getting available prototypes:', error);
            throw error;
        }
    }

    // Generate ops prototype JSON file
    async generateOpsPrototype(projectId: number, opName: string = 'add_custom', prototypeName: string = 'add_custom'): Promise<boolean> {
        try {
            if (!projectId || projectId <= 0) {
                throw new Error('Valid project ID is required');
            }

            // Get the project to access its path
            const project = await this.database.getProjectById(projectId);
            if (!project || !project.project_path) {
                throw new Error(`Project with ID ${projectId} not found or has no path`);
            }

            return await this.generateOpsPrototypeJson(project.project_path, opName, prototypeName);
        } catch (error) {
            console.error('Error generating ops prototype:', error);
            throw error;
        }
    }

    // Helper: Generate ops prototype JSON file in a specific project path
    private async generateOpsPrototypeJson(projectPath: string, opName: string = 'add_custom', prototypeName: string = 'add_custom'): Promise<boolean> {
        try {
            const fs = await import('fs');
            const path = await import('path');

            // Define paths
            const projectDir = path.resolve(projectPath);
            let opsPath = path.join(projectDir, `${opName}.json`);
            const opsPrototypeJsonPath = path.join(this.context.extensionPath, 'resources', 'ops_prototype', `${prototypeName}.json`);

            // Check if the prototype template exists
            if (!fs.existsSync(opsPrototypeJsonPath)) {
                console.error("✗ Prototype template does not exist:", opsPrototypeJsonPath);
                throw new Error(`Prototype template does not exist: ${prototypeName}`);
            }

            // Find an available filename (check for existing files and append a counter)
            let counter = 1;
            const originalOpsPath = opsPath;
            while (fs.existsSync(opsPath)) {
                opsPath = path.join(projectDir, `${opName}_${counter}.json`);
                counter++;
            }

            // Read the prototype template
            const prototypeJsonContent = await fs.promises.readFile(opsPrototypeJsonPath, 'utf-8');
            let prototypeJson = JSON.parse(prototypeJsonContent);

            // If it's an array, update the first element's op name, otherwise update the object directly
            if (Array.isArray(prototypeJson) && prototypeJson.length > 0) {
                prototypeJson[0].op = opName;
            } else if (typeof prototypeJson === 'object') {
                prototypeJson.op = opName;
            }

            // Write the modified prototype to the project directory
            await fs.promises.writeFile(opsPath, JSON.stringify(prototypeJson, null, 4), 'utf-8');

            console.log(`✓ Successfully created prototype: ${path.basename(opsPath)}`);
            return true;
        } catch (error) {
            console.error(`✗ Failed to generate ops prototype:`, error);
            throw new Error(`Failed to generate ops prototype: ${error}`);
        }
    }

    /**
     * Execute extraction command using system tools
     */
    private async executeExtractionCommand(archivePath: string, targetPath: string): Promise<any> {
        const { exec } = await import('child_process');
        const { promisify } = await import('util');
        const execAsync = promisify(exec);

        // Try to extract using unzip command first (most common for zip files)
        return await execAsync(`unzip -q "${archivePath}" -d "${targetPath}"`, {
            windowsHide: true
        }).catch(() => {
            // If unzip fails, try with tar (might work for some zip files)
            return execAsync(`tar -xf "${archivePath}" -C "${targetPath}"`, {
                windowsHide: true
            }).catch(() => {
                // Last resort - try PowerShell Expand-Archive on Windows
                return execAsync(`powershell -command "Expand-Archive -Path '${archivePath}' -DestinationPath '${targetPath}' -Force"`, {
                    windowsHide: true
                }).catch((error) => {
                    console.error('All extraction methods failed:', error);
                    throw error;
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

    // Public database access methods for the webview message system
    // These methods are needed to allow WebviewMessageList.ts to access database operations

    // Project operations
    async createProject(projectData: any) {
        return await this.database.createProject(projectData);
    }

    async getProjectByPath(path: string) {
        return await this.database.getProjectByPath(path);
    }

    async updateProject(id: number | undefined, updates: any) {
        return await this.database.updateProject(id, updates);
    }

    async deleteProject(id: number | undefined) {
        return await this.database.deleteProject(id);
    }

    async getAllProjects() {
        return await this.database.getAllProjects();
    }

    // Config operations
    async createConfig(configData: any) {
        return await this.database.createConfig(configData);
    }

    async getConfigById(id: number) {
        return await this.database.getConfigById(id);
    }

    async getConfigsByProjectId(projectId: number) {
        return await this.database.getConfigsByProjectId(projectId);
    }

    async updateConfig(id: number, updates: any) {
        return await this.database.updateConfig(id, updates);
    }

    async deleteConfig(id: number) {
        return await this.database.deleteConfig(id);
    }

    // Operator operations
    async createOperator(operatorData: any) {
        return await this.database.createOperator(operatorData);
    }

    async getOperatorById(id: number) {
        return await this.database.getOperatorById(id);
    }

    async getOperatorsByProjectId(projectId: number) {
        return await this.database.getOperatorsByProjectId(projectId);
    }

    async updateOperator(id: number, updates: any) {
        return await this.database.updateOperator(id, updates);
    }

    async deleteOperator(id: number) {
        return await this.database.deleteOperator(id);
    }

    // Utility methods
    async exportData() {
        return await this.database.exportData();
    }

    async importData(data: any) {
        return await this.database.importData(data);
    }
}