import { db, TConfig } from '../Database';

// Define response types similar to backend
interface ApiResponse<T = any> {
    code: number;
    data?: T;
    message: string;
}

// Config service
export class ConfigService {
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
}

// Configuration process registry pattern methods
export class ConfigServiceExtended extends ConfigService {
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

            // Import the config process registry to access the configuration handlers
            const { configProcessRegistry } = await import('./configProcessRegistry');

            if (!configProcessRegistry[configType]) {
                return {
                    code: 400,
                    message: 'invalid config_type'
                };
            }

            // For simplicity, we'll call the generic getBuildConfig for now
            // In a real implementation, this would use the registry to get specific config
            const configs = await db.getConfigsByProjectId(projectId);

            // Filter configs by type
            const filteredConfigs = configs.filter(config => config.config_type === configType);

            if (op) {
                // Further filter by operator if provided
                const opFiltered = filteredConfigs.filter(config => config.op === op);
                return {
                    code: 0,
                    data: opFiltered,
                    message: 'success'
                };
            }

            return {
                code: 0,
                data: filteredConfigs,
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

    static async saveConfigByType(
        configType: string,
        data: any[]
    ): Promise<ApiResponse<any[]>> {
        try {
            if (!data) {
                return {
                    code: 400,
                    message: 'data is required'
                };
            }

            // Import the config process registry to access the configuration handlers
            const { configProcessRegistry } = await import('./configProcessRegistry');

            if (!configProcessRegistry[configType]) {
                return {
                    code: 400,
                    message: 'invalid config_type'
                };
            }

            // For now, we'll call the postConfig handler from the registry
            // In a real implementation, this would use the registry to process the config
            const configResults = []; // Placeholder - would use registry in real implementation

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
            // In a real implementation, this would use the config process registry
            // For now, we'll search and delete by name
            const configs = await db.getConfigsByProjectId(projectId);
            const filteredConfigs = configs.filter(config => config.config_name === configName);

            let deleteCount = 0;
            for (const config of filteredConfigs) {
                if (config.id) {
                    const success = await db.deleteConfig(config.id);
                    if (success) deleteCount++;
                }
            }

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
}