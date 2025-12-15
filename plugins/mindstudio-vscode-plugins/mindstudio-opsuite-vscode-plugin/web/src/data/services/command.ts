import { db } from '../Database';

// Define response types similar to backend
interface ApiResponse<T = any> {
    code: number;
    data?: T;
    message: string;
}

// Command generation services
export class CommandService {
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