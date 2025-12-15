import { db, TConfig } from '../Database';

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
export const configProcessRegistry: { [key: string]: BaseConfiguration } = {
    'default': new DefaultConfiguration(),
    'build': new BuildConfiguration(),
    'sanitizer': new SanitizerConfiguration(),
    'opprof': new OpProfConfiguration()
};