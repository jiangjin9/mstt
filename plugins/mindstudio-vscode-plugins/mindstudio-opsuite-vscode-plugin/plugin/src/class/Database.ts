/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';

// Define the same models as used in the frontend database
export interface Project {
  id: number;
  project_name: string | undefined;
  project_path: string | undefined;
  ascend_env_script?: string;
  create_by?: string;
  create_time: string;
  update_by?: string;
  update_time: string;
}

export interface TConfig {
  id: number;
  config_name: string;
  config_type: string;
  script: string;
  target_dir?: string;
  target_file?: string;
  custom_options?: string;
  user_options: any;
  project_id: number;
  op?: string;
  create_by?: string;
  create_time: string;
  update_by?: string;
  update_time: string;
}

export interface TaskRecord {
  id: number;
  task_type?: string;
  status: number;
  task_time?: number;
  result_message?: string;
  create_by?: string;
  create_time: string;
  update_by?: string;
  update_time: string;
}

export interface Operator {
  id: number;
  project_id: number;
  op_class?: string;
  op_name: string;
  op_type: string;
  op_path?: string;
  ascend_env_script?: string;
  examples?: string;
  create_by?: string;
  create_time: string;
  update_by?: string;
  update_time: string;
}

export interface Sanitizer {
  id: number;
  task_id: number;
  project_id: number;
  sanitizer_name: string;
  op?: string;
  config?: string;
  output_path?: string;
  statistic?: string;
  create_by?: string;
  create_time: string;
  update_by?: string;
  update_time: string;
}

export interface SanitizerDetail {
  id: number;
  sanitizer_id: number;
  type?: string;
  source_file?: string;
  source_file_line?: number;
  description?: string;
  detail?: string;
  create_by?: string;
  create_time: string;
  update_by?: string;
  update_time: string;
}

export interface OpProf {
  id: number;
  task_id: number;
  project_id: number;
  opprof_name: string;
  op?: string;
  config?: string;
  output_path?: string;
  analysis_type?: string;
  create_by?: string;
  create_time: string;
  update_by?: string;
  update_time: string;
}

/**
 * Simple file-based database implementation for VSCode extension
 * This replaces the backend database functionality
 */
export class ExtensionDatabase {
  private dbPath: string;
  private data: {
    projects: Project[];
    configs: TConfig[];
    taskRecords: TaskRecord[];
    operators: Operator[];
    sanitizers: Sanitizer[];
    sanitizerDetails: SanitizerDetail[];
    opProfs: OpProf[];
  };
  private nextId: number = 1;

  constructor(context: vscode.ExtensionContext) {
    // Use extension's global storage path for persistence
    this.dbPath = path.join(context.globalStorageUri.fsPath, 'database.json');
    this.data = {
      projects: [],
      configs: [],
      taskRecords: [],
      operators: [],
      sanitizers: [],
      sanitizerDetails: [],
      opProfs: []
    };
    this.loadData();
  }

  private loadData() {
    try {
      if (fs.existsSync(this.dbPath)) {
        const fileContent = fs.readFileSync(this.dbPath, 'utf8');
        const parsed = JSON.parse(fileContent);
        this.data = parsed.data || this.data;
        this.nextId = parsed.nextId || this.nextId;
      } else {
        // Create directory if it doesn't exist
        const dir = path.dirname(this.dbPath);
        if (!fs.existsSync(dir)) {
          fs.mkdirSync(dir, { recursive: true });
        }
      }
    } catch (error) {
      console.error('Error loading database:', error);
      // Initialize with empty data if there's an error
      this.data = {
        projects: [],
        configs: [],
        taskRecords: [],
        operators: [],
        sanitizers: [],
        sanitizerDetails: [],
        opProfs: []
      };
    }
  }

  private saveData() {
    try {
      const dir = path.dirname(this.dbPath);
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
      }
      
      const dataToSave = {
        data: this.data,
        nextId: this.nextId
      };
      
      fs.writeFileSync(this.dbPath, JSON.stringify(dataToSave, null, 2));
    } catch (error) {
      console.error('Error saving database:', error);
    }
  }

  // Project operations
  async createProject(projectData: Omit<Project, 'id' | 'create_time' | 'update_time'>): Promise<Project> {
    try {
      // Validate required fields
      if (!projectData.project_path || !projectData.project_name) {
        throw new Error('project_path and project_name are required');
      }

      const newProject: Project = {
        ...projectData,
        id: this.nextId++,
        create_time: new Date().toISOString(),
        update_time: new Date().toISOString()
      };

      this.data.projects.push(newProject);
      this.saveData();
      return newProject;
    } catch (error) {
      console.error('Error creating project:', error);
      throw error;
    }
  }

  async getProjectById(id: number): Promise<Project | undefined> {
    try {
      if (!id) {
        throw new Error('Project ID is required');
      }
      return this.data.projects.find(project => project.id === id);
    } catch (error) {
      console.error('Error getting project by ID:', error);
      throw error;
    }
  }

  async getProjectByPath(projectPath: string | undefined): Promise<Project | undefined> {
    try {
      if (!projectPath) {
        throw new Error('Project path is required');
      }
      return this.data.projects.find(project => project.project_path === projectPath);
    } catch (error) {
      console.error('Error getting project by path:', error);
      throw error;
    }
  }

  async getAllProjects(): Promise<Project[]> {
    try {
      return [...this.data.projects];
    } catch (error) {
      console.error('Error getting all projects:', error);
      throw error;
    }
  }

  async updateProject(id: number | undefined, updates: Partial<Project>): Promise<Project | undefined> {
    try {
      if (!id) {
        throw new Error('Project ID is required');
      }

      const index = this.data.projects.findIndex(project => project.id === id);
      if (index !== -1) {
        const project = this.data.projects[index];
        this.data.projects[index] = {
          ...project,
          ...updates,
          update_time: new Date().toISOString()
        };
        this.saveData();
        return this.data.projects[index];
      }
      return undefined;
    } catch (error) {
      console.error('Error updating project:', error);
      throw error;
    }
  }

  // Config operations
  async createConfig(configData: Omit<TConfig, 'id' | 'create_time' | 'update_time'>): Promise<TConfig> {
    const newConfig: TConfig = {
      ...configData,
      id: this.nextId++,
      create_time: new Date().toISOString(),
      update_time: new Date().toISOString()
    };

    this.data.configs.push(newConfig);
    this.saveData();
    return newConfig;
  }

  async getConfigById(id: number): Promise<TConfig | undefined> {
    return this.data.configs.find(config => config.id === id);
  }

  async getConfigsByProjectId(projectId: number): Promise<TConfig[]> {
    return this.data.configs.filter(config => config.project_id === projectId);
  }

  async updateConfig(id: number, updates: Partial<TConfig>): Promise<TConfig | undefined> {
    const index = this.data.configs.findIndex(config => config.id === id);
    if (index !== -1) {
      const config = this.data.configs[index];
      this.data.configs[index] = {
        ...config,
        ...updates,
        update_time: new Date().toISOString()
      };
      this.saveData();
      return this.data.configs[index];
    }
    return undefined;
  }

  async deleteConfig(id: number): Promise<boolean> {
    const initialLength = this.data.configs.length;
    this.data.configs = this.data.configs.filter(config => config.id !== id);
    const deleted = this.data.configs.length !== initialLength;
    if (deleted) {
      this.saveData();
    }
    return deleted;
  }

  // Operator operations
  async createOperator(operatorData: Omit<Operator, 'id' | 'create_time' | 'update_time'>): Promise<Operator> {
    const newOperator: Operator = {
      ...operatorData,
      id: this.nextId++,
      create_time: new Date().toISOString(),
      update_time: new Date().toISOString()
    };

    this.data.operators.push(newOperator);
    this.saveData();
    return newOperator;
  }

  async getOperatorById(id: number): Promise<Operator | undefined> {
    return this.data.operators.find(operator => operator.id === id);
  }

  async getOperatorsByProjectId(projectId: number): Promise<Operator[]> {
    return this.data.operators.filter(operator => operator.project_id === projectId);
  }

  async updateOperator(id: number, updates: Partial<Operator>): Promise<Operator | undefined> {
    const index = this.data.operators.findIndex(operator => operator.id === id);
    if (index !== -1) {
      const operator = this.data.operators[index];
      this.data.operators[index] = {
        ...operator,
        ...updates,
        update_time: new Date().toISOString()
      };
      this.saveData();
      return this.data.operators[index];
    }
    return undefined;
  }

  async deleteOperator(id: number): Promise<boolean> {
    const initialLength = this.data.operators.length;
    this.data.operators = this.data.operators.filter(operator => operator.id !== id);
    const deleted = this.data.operators.length !== initialLength;
    if (deleted) {
      this.saveData();
    }
    return deleted;
  }

  // Task Record operations
  async createTaskRecord(taskData: Omit<TaskRecord, 'id' | 'create_time' | 'update_time'>): Promise<TaskRecord> {
    const newTaskRecord: TaskRecord = {
      ...taskData,
      id: this.nextId++,
      create_time: new Date().toISOString(),
      update_time: new Date().toISOString()
    };

    this.data.taskRecords.push(newTaskRecord);
    this.saveData();
    return newTaskRecord;
  }

  async getTaskRecordById(id: number): Promise<TaskRecord | undefined> {
    return this.data.taskRecords.find(taskRecord => taskRecord.id === id);
  }

  async getTaskRecordsByProjectId(projectId: number): Promise<TaskRecord[]> {
    // Assuming task records are associated with projects through other entities
    // For now returning all records, would need to be adjusted based on actual requirements
    return [...this.data.taskRecords];
  }

  async updateTaskRecord(id: number, updates: Partial<TaskRecord>): Promise<TaskRecord | undefined> {
    const index = this.data.taskRecords.findIndex(taskRecord => taskRecord.id === id);
    if (index !== -1) {
      const taskRecord = this.data.taskRecords[index];
      this.data.taskRecords[index] = {
        ...taskRecord,
        ...updates,
        update_time: new Date().toISOString()
      };
      this.saveData();
      return this.data.taskRecords[index];
    }
    return undefined;
  }

  async deleteTaskRecord(id: number): Promise<boolean> {
    const initialLength = this.data.taskRecords.length;
    this.data.taskRecords = this.data.taskRecords.filter(taskRecord => taskRecord.id !== id);
    const deleted = this.data.taskRecords.length !== initialLength;
    if (deleted) {
      this.saveData();
    }
    return deleted;
  }

  async deleteProject(id: number | undefined): Promise<boolean> {
    try {
      if (!id) {
        throw new Error('Project ID is required');
      }

      const initialLength = this.data.projects.length;
      this.data.projects = this.data.projects.filter(project => project.id !== id);
      const deleted = this.data.projects.length !== initialLength;
      if (deleted) {
        this.saveData();
      }
      return deleted;
    } catch (error) {
      console.error('Error deleting project:', error);
      throw error;
    }
  }

  // Additional operations would be implemented here as needed...

  // Utility methods for data management
  exportData(): any {
    return { ...this.data };
  }

  importData(data: any) {
    this.data = { ...data };
    this.saveData();
  }
}