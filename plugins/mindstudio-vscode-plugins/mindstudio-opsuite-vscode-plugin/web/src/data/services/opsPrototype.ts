// Define response types similar to backend
interface ApiResponse<T = any> {
    code: number;
    data?: T;
    message: string;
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