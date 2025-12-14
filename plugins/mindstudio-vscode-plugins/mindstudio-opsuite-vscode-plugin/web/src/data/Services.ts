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
        await db.updateProject(existingProject.id, { ascend_env_script });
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
        code: 1,
        message: 'Failed to create project'
      };
    }
  }

  static async deleteProject(data: { project_id?: number; project_path?: string }): Promise<ApiResponse<null>> {
    try {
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
      } else {
        return {
          code: 400,
          message: 'project_id or project_path is required'
        };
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

// Additional services for other backend endpoints would go here
// (For example: ops, ops_prototype, command, system_api services)