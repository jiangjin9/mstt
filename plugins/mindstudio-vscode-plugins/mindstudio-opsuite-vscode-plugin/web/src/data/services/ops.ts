import { db } from '../Database';

// Define response types similar to backend
interface ApiResponse<T = any> {
    code: number;
    data?: T;
    message: string;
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