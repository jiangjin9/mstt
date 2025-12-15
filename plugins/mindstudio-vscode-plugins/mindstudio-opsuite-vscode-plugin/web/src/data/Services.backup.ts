/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import { db, Project, TConfig } from './Database';

// Define response types similar to backend
interface ApiResponse<T = any> {
  code: number;
  data?: T;
  message: string;
}

// Project service
export class ProjectService {
  static async createProject(data: { project_path: string; project_name: string; ascend_env_script?: string }): Promise<ApiResponse<number>> {
    try {
      const { project_path, project_name, ascend_env_script } = data;

      // Validate required fields
      if (!project_path || !project_name) {
        return {
          code: 400,
          message: 'project_path and project_name are required'
        };
      }

      // Check if project already exists by path
      const existingProject = await db.getProjectByPath(project_path);
      if (existingProject) {
        if (!ascend_env_script) {
          return {
            code: 0,
            data: existingProject.id,
            message: 'success'
          };
        }
        // Update existing project with new ascend_env_script
        await db.updateProject(existingProject.id, {
          ascend_env_script,
          update_time: new Date().toISOString()
        });
        return {
          code: 0,
          data: existingProject.id,
          message: 'success'
        };
      }

      // Create new project
      const newProject = await db.createProject({
        project_path,
        project_name,
        ascend_env_script
      });

      return {
        code: 0,
        data: newProject.id,
        message: 'success'
      };
    } catch (error) {
      console.error('Error creating project:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async deleteProject(data: { project_id?: number; project_path?: string }): Promise<ApiResponse<null>> {
    try {
      if (!data.project_id && !data.project_path) {
        return {
          code: 400,
          message: 'project_id or project_path is required'
        };
      }

      if (data.project_id) {
        const success = await db.deleteProject(data.project_id);
        if (!success) {
          return {
            code: 400,
            message: 'project not found'
          };
        }
      } else if (data.project_path) {
        const project = await db.getProjectByPath(data.project_path);
        if (!project) {
          return {
            code: 400,
            message: 'project not found'
          };
        }
        const success = await db.deleteProject(project.id);
        if (!success) {
          return {
            code: 400,
            message: 'project not found'
          };
        }
      }

      return {
        code: 0,
        data: null,
        message: 'success'
      };
    } catch (error) {
      console.error('Error deleting project:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async getProjectById(projectId: number): Promise<ApiResponse<Project | undefined>> {
    try {
      const project = await db.getProjectById(projectId);
      
      return {
        code: 0,
        data: project,
        message: project ? 'success' : 'project not found'
      };
    } catch (error) {
      console.error('Error getting project:', error);
      return {
        code: 1,
        message: 'Failed to get project'
      };
    }
  }

  static async getProjectByPath(projectPath: string): Promise<ApiResponse<Project | undefined>> {
    try {
      const project = await db.getProjectByPath(projectPath);
      
      return {
        code: 0,
        data: project,
        message: project ? 'success' : 'project not found'
      };
    } catch (error) {
      console.error('Error getting project:', error);
      return {
        code: 1,
        message: 'Failed to get project'
      };
    }
  }
}

// Configuration process registry pattern
abstract class BaseConfiguration {
  abstract getName(): string;

  async deleteConfig(projectId: number, configName: string): Promise<number> {
    const configs = await db.getConfigsByProjectId(projectId);
    const filteredConfigs = configs.filter(config => config.config_name === configName);

    let deleteCount = 0;
    for (const config of filteredConfigs) {
      if (config.id) {
        const success = await db.deleteConfig(config.id);
        if (success) deleteCount++;
      }
    }

    return deleteCount;
  }

  async getConfig(projectId: number, configType: string, op?: string): Promise<any[]> {
    let configs = await db.getConfigsByProjectId(projectId);
    configs = configs.filter(config => config.config_type === configType);

    if (op) {
      configs = configs.filter(config => config.op === op);
    }

    return configs.map(config => ({
      config_id: config.id,
      config_name: config.config_name,
      op: config.op,
      script: config.script,
      config_type: config.config_type,
      user_options: config.user_options,
      custom_options: config.custom_options,
      target_file: config.target_file,
      target_dir: config.target_dir
    }));
  }

  async postConfig(dataList: any[]): Promise<any[]> {
    const results: any[] = [];

    for (const processData of dataList) {
      if (!processData.user_options) {
        throw new Error("user_options is required");
      }

      const { config_id, config_type, user_options, project_id, op, script, custom_options, target_file, target_dir, config_name } = processData;

      const extractedFields = this.processExtractedFields(user_options);
      const customOptions = this.processCustomOptions(processData);

      const configData = {
        config_type,
        project_id,
        op: extractedFields.op || op,
        script: extractedFields.script || script || user_options.script,
        custom_options: customOptions.join(' '),
        user_options,
        target_file: extractedFields.target_file || target_file,
        target_dir: extractedFields.target_dir || target_dir,
        config_name: extractedFields.config_name || config_name,
      };

      let result;
      if (config_id) {
        // Update existing config
        await db.updateConfig(config_id, configData);
        result = {
          config_id,
          operation: "update",
          status: "success"
        };
      } else {
        // Create new config
        const newConfig = await db.createConfig(configData);
        result = {
          config_id: newConfig.id,
          operation: "create",
          status: "success"
        };
      }

      results.push(result);
    }

    return results;
  }

  defaultConfig(project: any, op: any, configType?: string): any[] {
    return [{
      config_type: configType,
      project_id: project.id,
      user_options: {
        op: op.op_name,
        script: `bash ${op.op_path || 'default_script.sh'}`,
        config_name: op.op_name,
        target_dir: './build',
        target_file: `${op.op_name}.so`
      }
    }];
  }

  private processExtractedFields(userOptions: any): any {
    const extractedFields: any = {};
    const fieldMappings = {
      'op': 'op',
      'target_file': 'target_file',
      'target_dir': 'target_dir',
      'config_name': 'config_name',
      'script': 'script',
    };

    for (const [key, value] of Object.entries(fieldMappings)) {
      if (key in userOptions) {
        if (key === 'op' && Array.isArray(userOptions[key])) {
          extractedFields[key] = userOptions[key].join(',');
        } else {
          extractedFields[key] = userOptions[key];
        }
      }
    }

    return extractedFields;
  }

  protected processCustomOptions(processData: any): string[] {
    // Default implementation returns empty array
    return [];
  }

  protected mergeConfig(...configsList: any[]): any {
    const mergedConfigs: any = {};
    for (const configs of configsList) {
      if (configs && Array.isArray(configs)) {
        for (const config of configs) {
          if (config && config.config_name) {
            const configName = config.config_name;
            if (configName in mergedConfigs) {
              mergedConfigs[configName].push(config);
            } else {
              mergedConfigs[configName] = [config];
            }
          }
        }
      }
    }
    return mergedConfigs;
  }
}

class DefaultConfiguration extends BaseConfiguration {
  getName(): string {
    return "default";
  }

  protected processCustomOptions(processData: any): string[] {
    return [];
  }
}

class BuildConfiguration extends BaseConfiguration {
  getName(): string {
    return "build";
  }

  async getConfig(projectId: number, configType: string, op?: string): Promise<any[]> {
    const buildOpConfigs = await super.getConfig(projectId, 'build_op', op);
    const buildExampleConfigs = await super.getConfig(projectId, 'build_example', op);
    return this.mergeConfig(buildExampleConfigs, buildOpConfigs);
  }

  defaultConfig(project: any, op: any, configType?: string): any[] {
    const temp = super.defaultConfig(project, op, 'build_op');
    const defaultOpConfig = temp[0];
    const defaultExampleConfig = super.defaultConfig(project, op, 'build_example')[0];
    return [defaultOpConfig, defaultExampleConfig];
  }

  protected processCustomOptions(processData: any): string[] {
    const configType = processData.config_type || '';
    const userOptions = processData.user_options || {};
    const customOptionsParts: string[] = [];

    if (userOptions.soc) {
      customOptionsParts.push(`--soc=${userOptions.soc}`);
    }
    if (userOptions.vendor_name) {
      customOptionsParts.push(`--vendor=${userOptions.vendor_name}`);
    }
    if (userOptions.advanced_param) {
      customOptionsParts.push(...this.processAdvancedParam(userOptions.advanced_param));
    }
    if (configType === 'build_example' && userOptions.mode) {
      customOptionsParts.push(`--mode=${userOptions.mode}`);
    }

    return customOptionsParts;
  }

  private processAdvancedParam(advancedParam: any[]): string[] {
    const customOptionsParts: string[] = [];

    if (!advancedParam || !Array.isArray(advancedParam)) {
      throw new Error("advanced_param must be a list");
    }

    for (const param of advancedParam) {
      const key = param?.key;
      const value = param?.value;
      if (value) {
        customOptionsParts.push(`--${key}=${value}`);
      } else {
        customOptionsParts.push(`--${key}`);
      }
    }

    return customOptionsParts;
  }
}

class SanitizerConfiguration extends BaseConfiguration {
  getName(): string {
    return "sanitizer";
  }

  async getConfig(projectId: number, configType: string, op?: string): Promise<any[]> {
    return this.mergeConfig(await super.getConfig(projectId, configType, op));
  }

  defaultConfig(project: any, op: any, configType: string = 'sanitizer'): any[] {
    const baseConfig = super.defaultConfig(project, op, configType);
    baseConfig[0].user_options.detection = {
      'memcheck': 'default'
    };
    return baseConfig;
  }

  protected processCustomOptions(processData: any): string[] {
    const userOptions = processData.user_options || {};
    const customOptionsParts: string[] = [];

    const detectionOpts = processData.detection || {};
    for (const [detectionOpt, options] of Object.entries(detectionOpts)) {
      if (!options || options === '') continue;

      customOptionsParts.push(`-t ${detectionOpt}`);
      const opts = (options as string).split(',').map(opt => opt.trim()).filter(opt => opt);

      for (const opt of opts) {
        if (opt === 'default') continue;
        customOptionsParts.push(`--${opt}=yes`);
      }
    }

    if (userOptions.log_level) {
      customOptionsParts.push(`--log-level=${userOptions.log_level}`);
    }
    if (userOptions['max_debug_size']) {
      customOptionsParts.push(`--max-debug-size=${userOptions['max_debug_size']}`);
    }
    if (userOptions['block-id']) {
      customOptionsParts.push(`--block-id=${userOptions['block_id']}`);
    }

    return customOptionsParts;
  }
}

class OpProfConfiguration extends BaseConfiguration {
  getName(): string {
    return "opprof";
  }

  async getConfig(projectId: number, configType: string, op?: string): Promise<any[]> {
    const onBoardConfigs = await super.getConfig(projectId, 'on_board', op);
    const simulateConfigs = await super.getConfig(projectId, 'simulate', op);
    return this.mergeConfig(onBoardConfigs, simulateConfigs);
  }

  defaultConfig(project: any, op: any, configType: string = 'opprof'): any[] {
    const onBoardConfig = super.defaultConfig(project, op, 'on_board')[0];
    const simulateConfig = super.defaultConfig(project, op, 'simulate')[0];
    simulateConfig.user_options.soc_version = 'Ascend910B3'; // Default, should come from settings
    return [onBoardConfig, simulateConfig];
  }

  protected processCustomOptions(processData: any): string[] {
    const userOptions = processData.user_options || {};
    const customOptionsParts: string[] = [];

    if (userOptions.aic_metrics) {
      customOptionsParts.push(`--aic-metrics=${userOptions.aic_metrics}`);
    }
    if (userOptions.replay_mode) {
      customOptionsParts.push(`--replay-mode=${userOptions.replay_mode}`);
    }
    if ('warm_up' in userOptions) {
      customOptionsParts.push(`--warm_up-ip=${userOptions['warm_up']}`);
    }
    if (userOptions.soc_version) {
      customOptionsParts.push(`--soc-version=${userOptions.soc_version}`);
    }
    if (userOptions.mstx === 'on') {
      customOptionsParts.push(`--mstx=on`);
      if (userOptions.mstx_include) {
        customOptionsParts.push(`--mstx-include=${userOptions.mstx_include}`);
      }
    }
    if (userOptions.dump === 'on') {
      customOptionsParts.push(`--dump=on`);
    }

    return customOptionsParts;
  }
}

// Configuration process registry
const configProcessRegistry: { [key: string]: BaseConfiguration } = {
  'default': new DefaultConfiguration(),
  'build': new BuildConfiguration(),
  'sanitizer': new SanitizerConfiguration(),
  'opprof': new OpProfConfiguration()
};

// Config service
export class ConfigService {
  static async getConfigByType(
    configType: string,
    projectId: number,
    op?: string
  ): Promise<ApiResponse<any[]>> {
    try {
      if (!projectId) {
        return {
          code: 400,
          message: 'project_id is required'
        };
      }

      if (!configProcessRegistry[configType]) {
        return {
          code: 400,
          message: 'invalid config_type'
        };
      }

      const configData = await configProcessRegistry[configType].getConfig(projectId, configType, op);

      return {
        code: 0,
        data: configData,
        message: 'success'
      };
    } catch (error) {
      console.error('Error getting config by type:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async getBuildConfig(projectId: number): Promise<ApiResponse<TConfig[]>> {
    try {
      const configs = await db.getConfigsByProjectId(projectId);

      return {
        code: 0,
        data: configs,
        message: 'success'
      };
    } catch (error) {
      console.error('Error getting build config:', error);
      return {
        code: 1,
        message: 'Failed to get build config'
      };
    }
  }

  static async saveConfigByType(
    configType: string,
    data: any[]
  ): Promise<ApiResponse<any[]>> {
    try {
      if (!data || !configProcessRegistry[configType]) {
        return {
          code: 400,
          message: 'invalid data or config_type'
        };
      }

      const configResults = await configProcessRegistry[configType].postConfig(data);

      return {
        code: 0,
        data: configResults,
        message: 'success'
      };
    } catch (error) {
      console.error('Error saving config by type:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async deleteConfigByName(projectId: number, configName: string): Promise<ApiResponse<number>> {
    try {
      if (!projectId) {
        return {
          code: 400,
          message: 'project_id is required'
        };
      }

      if (!configName) {
        return {
          code: 400,
          message: 'config_name is required'
        };
      }

      // Use the default configuration handler for deletion
      const deleteCount = await configProcessRegistry['default'].deleteConfig(projectId, configName);

      return {
        code: 0,
        data: deleteCount,
        message: 'success'
      };
    } catch (error) {
      console.error('Error deleting config:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async saveBuildConfig(data: any[]): Promise<ApiResponse<null>> {
    try {
      for (const configData of data) {
        const { config_id, config_type, user_options, project_id, config_name } = configData;

        if (config_id) {
          // Update existing config
          await db.updateConfig(config_id, {
            config_type,
            user_options,
            config_name
          });
        } else {
          // Create new config - need project_id for this operation
          if (!project_id) {
            throw new Error('project_id is required to create a new config');
          }

          await db.createConfig({
            config_name: config_name || `Config_${Date.now()}`,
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

      return {
        code: 0,
        message: 'success'
      };
    } catch (error) {
      console.error('Error saving build config:', error);
      return {
        code: 1,
        message: 'Failed to save build config'
      };
    }
  }

  // Command generation services
  static async getBuildOpCommand(configId: string): Promise<ApiResponse<string>> {
    try {
      if (!configId) {
        return {
          code: 400,
          data: '-1',
          message: 'config_id is missing'
        };
      }

      // Get the config by ID
      const configIdNum = parseInt(configId, 10);
      if (isNaN(configIdNum)) {
        return {
          code: 400,
          data: '-1',
          message: 'invalid config_id'
        };
      }

      const config = await db.getConfigById(configIdNum);
      if (!config) {
        return {
          code: 400,
          data: '-1',
          message: 'config_id is invalid'
        };
      }

      if (!config.script) {
        return {
          code: 400,
          data: '-1',
          message: 'build_script_path is none'
        };
      }

      // Get project and operator
      const project = await db.getProjectById(config.project_id);
      if (!project) {
        return {
          code: 400,
          data: '-1',
          message: 'project not found'
        };
      }

      const operators = await db.getOperatorsByProjectId(config.project_id);
      const operator = operators.find(op => op.op_name === config.op);
      if (!operator) {
        return {
          code: 400,
          data: '-1',
          message: 'operator not found'
        };
      }

      // Build the command
      const sourceCann = project.ascend_env_script ? `. ${project.ascend_env_script}` : '. /usr/local/Ascend/ascend-toolkit/set_env.sh'; // default path
      const deployCmd = `chmod +x ${config.target_file || 'default.so'} && ${config.target_file || 'default.so'}`;
      const runPath = operator.op_path || `/tmp/ops/${operator.op_name}`;
      const cdCmd = `cd ${runPath}`;

      if (operator.op_type !== "ascend") {
        const buildCmd = `${config.script} ${config.custom_options || ''}`;
        const fullCommand = [sourceCann, cdCmd, buildCmd, deployCmd].join(' && ');
        return {
          code: 0,
          data: fullCommand,
          message: 'ok'
        };
      }

      // For Ascend type operators
      try {
        // Parse custom options to extract soc and vendor_name if available
        const customOptions = config.custom_options || '';
        const socMatch = customOptions.match(/--soc=([^ ]+)/);
        const soc = socMatch ? socMatch[1] : 'Ascend910B3'; // default
        const vendorNameMatch = customOptions.match(/--vendor=([^ ]+)/);
        const vendorName = vendorNameMatch ? vendorNameMatch[1] : 'custom';

        const op = config.op || 'default_op';
        const cmd = `${config.script} --pkg --soc=${soc} --vendor_name=${vendorName} --ops=${op}`;
        const fullCommand = [sourceCann, cdCmd, cmd, deployCmd].join(' && ');

        return {
          code: 0,
          data: fullCommand,
          message: 'ok'
        };
      } catch (parseError) {
        console.error('Error parsing command options:', parseError);
        return {
          code: 400,
          data: '-1',
          message: (parseError as Error).message
        };
      }
    } catch (error) {
      console.error('Error getting build op command:', error);
      return {
        code: 500,
        data: '-1',
        message: (error as Error).message
      };
    }
  }

  static async getBuildExampleCommand(configId: string): Promise<ApiResponse<string>> {
    try {
      if (!configId) {
        return {
          code: 400,
          data: '-1',
          message: 'config_id is missing'
        };
      }

      // Get the config by ID
      const configIdNum = parseInt(configId, 10);
      if (isNaN(configIdNum)) {
        return {
          code: 400,
          data: '-1',
          message: 'invalid config_id'
        };
      }

      const config = await db.getConfigById(configIdNum);
      if (!config) {
        return {
          code: 400,
          data: '-1',
          message: 'config_id is invalid'
        };
      }

      // Get project and operator
      const project = await db.getProjectById(config.project_id);
      if (!project) {
        return {
          code: 400,
          data: '-1',
          message: 'project not found'
        };
      }

      const operators = await db.getOperatorsByProjectId(config.project_id);
      const operator = operators.find(op => op.op_name === config.op);
      if (!operator) {
        return {
          code: 400,
          data: '-1',
          message: 'operator not found'
        };
      }

      // Build the command
      const sourceCann = project.ascend_env_script ? `. ${project.ascend_env_script}` : '. /usr/local/Ascend/ascend-toolkit/set_env.sh'; // default path
      const runPath = operator.op_path || `/tmp/ops/${operator.op_name}`;
      const cdCmd = `cd ${runPath}`;

      if (operator.op_type !== "ascend") {
        const cmd = `${config.script} ${config.custom_options || ''}`;
        const fullCommand = [sourceCann, cdCmd, cmd].join(' && ');
        return {
          code: 0,
          data: fullCommand,
          message: 'ok'
        };
      }

      // For Ascend type operators
      try {
        // Parse custom options to extract vendor_name, pkg_mode, and mode if available
        const customOptions = config.custom_options || '';
        const vendorNameMatch = customOptions.match(/--vendor=([^ ]+)/);
        const vendorName = vendorNameMatch ? vendorNameMatch[1] : 'custom';
        const pkgModeMatch = customOptions.match(/--pkg_mode=([^ ]+)/);
        const pkgMode = pkgModeMatch ? pkgModeMatch[1] : 'cust';
        const modeMatch = customOptions.match(/--mode=([^ ]+)/);
        const mode = modeMatch ? modeMatch[1] : 'eager';

        const op = config.op || 'default_op';
        const cmd = `${config.script} --run_example ${op} ${mode} ${pkgMode} ${vendorName}`;
        const fullCommand = [sourceCann, cdCmd, cmd].join(' && ');

        return {
          code: 0,
          data: fullCommand,
          message: 'ok'
        };
      } catch (parseError) {
        console.error('Error parsing command options:', parseError);
        return {
          code: 400,
          data: '-1',
          message: (parseError as Error).message
        };
      }
    } catch (error) {
      console.error('Error getting build example command:', error);
      return {
        code: 500,
        data: '-1',
        message: (error as Error).message
      };
    }
  }
}

// Ops service
export class OpsService {
  static async generateStructure(data: any): Promise<ApiResponse<number>> {
    try {
      // Validate required fields
      if (!data.project_id) {
        return {
          code: 400,
          message: 'project_id is required'
        };
      }

      // This would typically call an API endpoint, but since we're
      // not running a server anymore, we'll return a mock response
      // In a real implementation, this would communicate with the plugin
      return {
        code: 0,
        data: Math.floor(Math.random() * 1000), // Mock ID
        message: 'success'
      };
    } catch (error) {
      console.error('Error generating structure:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async getOps(data: { project_id: number }): Promise<ApiResponse<any[]>> {
    try {
      if (!data.project_id) {
        return {
          code: 400,
          message: 'project_id is required'
        };
      }

      // Get ops from local database
      const ops = await db.getOperatorsByProjectId(data.project_id);

      return {
        code: 0,
        data: ops,
        message: 'success'
      };
    } catch (error) {
      console.error('Error getting ops:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async deleteOps(project_id: number, op_name: string): Promise<ApiResponse<number>> {
    try {
      if (!project_id) {
        return {
          code: 400,
          message: 'project_id is required'
        };
      }
      if (!op_name) {
        return {
          code: 400,
          message: 'op_name is required'
        };
      }

      // Find the operator first
      const operators = await db.getOperatorsByProjectId(project_id);
      const operator = operators.find(op => op.op_name === op_name);

      if (!operator || !operator.id) {
        return {
          code: 400,
          message: 'operator not found'
        };
      }

      // Delete the operator
      const success = await db.deleteOperator(operator.id);
      if (!success) {
        return {
          code: 400,
          message: 'failed to delete operator'
        };
      }

      return {
        code: 0,
        data: 1, // Return count similar to the Python implementation
        message: 'success'
      };
    } catch (error) {
      console.error('Error deleting ops:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async addExistOp(data: any): Promise<ApiResponse<number>> {
    try {
      // Validate required fields
      if (!data.project_id) {
        return {
          code: 400,
          message: 'project_id is required'
        };
      }
      if (!data.op_class) {
        return {
          code: 400,
          message: 'op_class is required'
        };
      }
      if (!data.op_name) {
        return {
          code: 400,
          message: 'op_name is required'
        };
      }

      // Check if operator already exists
      const operators = await db.getOperatorsByProjectId(data.project_id);
      const existingOp = operators.find(op => op.op_name === data.op_name);

      if (existingOp) {
        return {
          code: 400,
          message: `operator name already exists: ${data.op_name}`
        };
      }

      // Create the operator
      const newOp = await db.createOperator({
        project_id: data.project_id,
        op_class: data.op_class,
        op_name: data.op_name,
        op_type: data.op_type || 'custom',
        op_path: data.op_path || '',
        ascend_env_script: data.ascend_env_script
      });

      // Generate default configurations for the new operator
      await OpsService.generateOperatorConfig(newOp, data.project_id);

      return {
        code: 0,
        data: newOp.id,
        message: 'success'
      };
    } catch (error) {
      console.error('Error adding existing op:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  // Helper to generate operator configs
  private static async generateOperatorConfig(op: any, projectId: number) {
    try {
      // Create default build config
      await db.createConfig({
        config_name: `${op.op_name}_build_config`,
        config_type: 'build_op',
        script: '',
        target_dir: './build',
        target_file: `${op.op_name}.so`,
        custom_options: '',
        user_options: {
          op_name: op.op_name,
          build_command: `cd ${op.op_path} && make`,
          build_options: ''
        },
        project_id: projectId,
        op: op.op_name
      });

      // Create default sanitizer config
      await db.createConfig({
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
        project_id: projectId,
        op: op.op_name
      });

      // Create default opprof config
      await db.createConfig({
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
        project_id: projectId,
        op: op.op_name
      });
    } catch (error) {
      console.error('Error generating operator config:', error);
      // Don't throw here as it's a helper function
    }
  }
}

// Ops Prototype service
export class OpsPrototypeService {
  static async listOpsPrototype(): Promise<ApiResponse<string[]>> {
    try {
      // In a real implementation, this would fetch from the plugin
      // For now, return empty array or mock data
      return {
        code: 0,
        data: ["add_custom"], // Mock response - would get actual prototypes from plugin
        message: 'success'
      };
    } catch (error) {
      console.error('Error listing ops prototype:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }

  static async generateOpsPrototype(data: { project_id: number; op_name?: string; prototype_name?: string }): Promise<ApiResponse<null>> {
    try {
      if (!data.project_id) {
        return {
          code: 400,
          message: 'project_id is required'
        };
      }

      // Mock response for now - would call plugin in real implementation
      return {
        code: 0,
        message: 'success'
      };
    } catch (error) {
      console.error('Error generating ops prototype:', error);
      return {
        code: 500,
        message: 'internal error'
      };
    }
  }
}