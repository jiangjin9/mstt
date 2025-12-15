/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import { ProjectService } from './services/project';
import { ConfigService, ConfigServiceExtended } from './services/config';
import { OpsService } from './services/ops';
import { OpsPrototypeService } from './services/opsPrototype';
import { CommandService } from './services/command';

// API-like functions that primarily call local database services
// For more complex operations that may need plugin integration,
// we'll have separate communication methods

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

  static async getConfigByType(configType: string, projectId: number, op?: string) {
    return ConfigServiceExtended.getConfigByType(configType, projectId, op);
  }

  static async postConfigByType(configType: string, data: any) {
    return ConfigServiceExtended.saveConfigByType(configType, data);
  }

  static async deleteConfigByName(projectId: number, configName: string) {
    return ConfigServiceExtended.deleteConfigByName(projectId, configName);
  }

  static async postBuildConfig(data: any) {
    return ConfigService.saveBuildConfig(data);
  }

  // Ops API - calling local services
  static async generateStructure(data: any) {
    return OpsService.generateStructure(data);
  }

  static async getOps(data: { project_id: number }) {
    return OpsService.getOps(data);
  }

  static async deleteOps(project_id: number, op_name: string) {
    return OpsService.deleteOps(project_id, op_name);
  }

  static async addExistOp(data: any) {
    return OpsService.addExistOp(data);
  }

  // Ops Prototype API - calling local services
  static async listOpsPrototype() {
    return OpsPrototypeService.listOpsPrototype();
  }

  static async generateOpsPrototype(data: { project_id: number; op_name?: string; prototype_name?: string }) {
    return OpsPrototypeService.generateOpsPrototype(data);
  }

  // Command API
  static async getBuildOpCommand(configId: string) {
    return CommandService.getBuildOpCommand(configId);
  }

  static async getBuildExampleCommand(configId: string) {
    return CommandService.getBuildExampleCommand(configId);
  }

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