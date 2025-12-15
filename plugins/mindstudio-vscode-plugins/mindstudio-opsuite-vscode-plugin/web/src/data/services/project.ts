import { db, Project } from '../Database';

// Define response types similar to backend
interface ApiResponse<T = any> {
    code: number;
    data?: T;
    message: string;
}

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