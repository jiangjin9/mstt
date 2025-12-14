/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import { ProjectService, ConfigService } from './Services';

// API-like functions that directly call the local database services
// These will replace the HTTP calls to the backend

export class ApiService {
  // Projects API
  static async postProjects(data: any) {
    return ProjectService.createProject(data);
  }

  static async deleteProjects(data: any) {
    return ProjectService.deleteProject(data);
  }

  // Config API
  static async getBuildConfig(projectId: number) {
    return ConfigService.getBuildConfig(projectId);
  }

  static async postBuildConfig(data: any) {
    return ConfigService.saveBuildConfig(data);
  }

  // Add other API methods as needed to replace backend endpoints
  // (For completeness, all endpoints that frontend currently uses should be implemented)
  
  // Health check endpoint
  static async getHealth() {
    return {
      code: 0,
      data: {
        status: 'healthy',
        service: 'vscode-local-service',
        user: 'frontend-only'
      },
      message: 'success'
    };
  }
}