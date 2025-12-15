/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

// In-memory database implementation for the frontend
// This will replace the backend database functionality

// Define the same models as in the backend
export interface Project {
  id?: number;
  project_name: string;
  project_path: string;
  ascend_env_script?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

export interface TConfig {
  id?: number;
  config_name: string;
  config_type: string;
  script: string;
  target_dir?: string;
  target_file?: string;
  custom_options?: string;
  user_options?: any;
  project_id: number;
  op?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

export interface TaskRecord {
  id?: number;
  task_type?: string;
  status: number;
  task_time?: number;
  result_message?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

export interface Operator {
  id?: number;
  task_id?: number;
  project_id: number;
  op_class?: string;
  op_name: string;
  op_type?: string;
  op_path?: string;
  ascend_env_script?: string;
  examples?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

export interface Sanitizer {
  id?: number;
  task_id: number;
  project_id: number;
  sanitizer_name: string;
  op?: string;
  config?: string;
  output_path?: string;
  statistic?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

export interface SanitizerDetail {
  id?: number;
  sanitizer_id: number;
  type?: string;
  source_file?: string;
  source_file_line?: number;
  description?: string;
  detail?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

export interface OpProf {
  id?: number;
  task_id: number;
  project_id: number;
  opprof_name: string;
  op?: string;
  config?: string;
  output_path?: string;
  analysis_type?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

// Database class to manage in-memory storage
class Database {
  private projects: Project[] = [];
  private configs: TConfig[] = [];
  private taskRecords: TaskRecord[] = [];
  private operators: Operator[] = [];
  private sanitizers: Sanitizer[] = [];
  private sanitizerDetails: SanitizerDetail[] = [];
  private opProfs: OpProf[] = [];
  private nextId: number = 1;

  constructor() {
    // Initialize with some sample data or from localStorage
    this.loadFromStorage();
  }

  private saveToStorage() {
    const data = {
      projects: this.projects,
      configs: this.configs,
      taskRecords: this.taskRecords,
      operators: this.operators,
      sanitizers: this.sanitizers,
      sanitizerDetails: this.sanitizerDetails,
      opProfs: this.opProfs,
      nextId: this.nextId
    };
    localStorage.setItem('mindstudio_database', JSON.stringify(data));
  }

  private loadFromStorage() {
    const stored = localStorage.getItem('mindstudio_database');
    if (stored) {
      const data = JSON.parse(stored);
      this.projects = data.projects || [];
      this.configs = data.configs || [];
      this.taskRecords = data.taskRecords || [];
      this.operators = data.operators || [];
      this.sanitizers = data.sanitizers || [];
      this.sanitizerDetails = data.sanitizerDetails || [];
      this.opProfs = data.opProfs || [];
      this.nextId = data.nextId || 1;
    }
  }

  // Project operations
  async createProject(project: Omit<Project, 'id' | 'create_time' | 'update_time'>): Promise<Project> {
    try {
      // Validate required fields
      if (!project.project_path || !project.project_name) {
        throw new Error('project_path and project_name are required');
      }

      const newProject: Project = {
        ...project,
        id: this.nextId++,
        create_time: new Date().toISOString(),
        update_time: new Date().toISOString()
      };
      this.projects.push(newProject);
      this.saveToStorage();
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
      return this.projects.find(project => project.id === id);
    } catch (error) {
      console.error('Error getting project by ID:', error);
      throw error;
    }
  }

  async getProjectByPath(path: string): Promise<Project | undefined> {
    try {
      if (!path) {
        throw new Error('Project path is required');
      }
      return this.projects.find(project => project.project_path === path);
    } catch (error) {
      console.error('Error getting project by path:', error);
      throw error;
    }
  }

  async updateProject(id: number | undefined, updates: Partial<Project>): Promise<Project | undefined> {
    try {
      if (!id) {
        throw new Error('Project ID is required');
      }

      const index = this.projects.findIndex(project => project.id === id);
      if (index !== -1) {
        const project = this.projects[index];
        this.projects[index] = {
          ...project,
          ...updates,
          update_time: new Date().toISOString()
        };
        this.saveToStorage();
        return this.projects[index];
      }
      return undefined;
    } catch (error) {
      console.error('Error updating project:', error);
      throw error;
    }
  }

  async deleteProject(id: number | undefined): Promise<boolean> {
    try {
      if (!id) {
        throw new Error('Project ID is required');
      }

      const initialLength = this.projects.length;
      this.projects = this.projects.filter(project => project.id !== id);
      const deleted = this.projects.length !== initialLength;
      if (deleted) {
        this.saveToStorage();
      }
      return deleted;
    } catch (error) {
      console.error('Error deleting project:', error);
      throw error;
    }
  }

  async getAllProjects(): Promise<Project[]> {
    return [...this.projects];
  }

  // Config operations
  async createConfig(config: Omit<TConfig, 'id' | 'create_time' | 'update_time'>): Promise<TConfig> {
    const newConfig: TConfig = {
      ...config,
      id: this.nextId++,
      create_time: new Date().toISOString(),
      update_time: new Date().toISOString()
    };
    this.configs.push(newConfig);
    this.saveToStorage();
    return newConfig;
  }

  async getConfigById(id: number): Promise<TConfig | undefined> {
    return this.configs.find(config => config.id === id);
  }

  async getConfigsByProjectId(projectId: number): Promise<TConfig[]> {
    return this.configs.filter(config => config.project_id === projectId);
  }

  async updateConfig(id: number, updates: Partial<TConfig>): Promise<TConfig | undefined> {
    const index = this.configs.findIndex(config => config.id === id);
    if (index !== -1) {
      const config = this.configs[index];
      this.configs[index] = {
        ...config,
        ...updates,
        update_time: new Date().toISOString()
      };
      this.saveToStorage();
      return this.configs[index];
    }
    return undefined;
  }

  async deleteConfig(id: number): Promise<boolean> {
    const initialLength = this.configs.length;
    this.configs = this.configs.filter(config => config.id !== id);
    const deleted = this.configs.length !== initialLength;
    if (deleted) {
      this.saveToStorage();
    }
    return deleted;
  }

  // Operator operations
  async createOperator(operator: Omit<Operator, 'id' | 'create_time' | 'update_time'>): Promise<Operator> {
    const newOperator: Operator = {
      ...operator,
      id: this.nextId++,
      create_time: new Date().toISOString(),
      update_time: new Date().toISOString()
    };
    this.operators.push(newOperator);
    this.saveToStorage();
    return newOperator;
  }

  async getOperatorById(id: number): Promise<Operator | undefined> {
    return this.operators.find(operator => operator.id === id);
  }

  async getOperatorsByProjectId(projectId: number): Promise<Operator[]> {
    return this.operators.filter(operator => operator.project_id === projectId);
  }

  async updateOperator(id: number, updates: Partial<Operator>): Promise<Operator | undefined> {
    const index = this.operators.findIndex(operator => operator.id === id);
    if (index !== -1) {
      const operator = this.operators[index];
      this.operators[index] = {
        ...operator,
        ...updates,
        update_time: new Date().toISOString()
      };
      this.saveToStorage();
      return this.operators[index];
    }
    return undefined;
  }

  async deleteOperator(id: number): Promise<boolean> {
    const initialLength = this.operators.length;
    this.operators = this.operators.filter(operator => operator.id !== id);
    const deleted = this.operators.length !== initialLength;
    if (deleted) {
      this.saveToStorage();
    }
    return deleted;
  }

  // Task Record operations
  async createTaskRecord(taskRecord: Omit<TaskRecord, 'id' | 'create_time' | 'update_time'>): Promise<TaskRecord> {
    const newTaskRecord: TaskRecord = {
      ...taskRecord,
      id: this.nextId++,
      create_time: new Date().toISOString(),
      update_time: new Date().toISOString()
    };
    this.taskRecords.push(newTaskRecord);
    this.saveToStorage();
    return newTaskRecord;
  }

  async getTaskRecordById(id: number): Promise<TaskRecord | undefined> {
    return this.taskRecords.find(taskRecord => taskRecord.id === id);
  }

  async updateTaskRecord(id: number, updates: Partial<TaskRecord>): Promise<TaskRecord | undefined> {
    const index = this.taskRecords.findIndex(taskRecord => taskRecord.id === id);
    if (index !== -1) {
      const taskRecord = this.taskRecords[index];
      this.taskRecords[index] = {
        ...taskRecord,
        ...updates,
        update_time: new Date().toISOString()
      };
      this.saveToStorage();
      return this.taskRecords[index];
    }
    return undefined;
  }

  async deleteTaskRecord(id: number): Promise<boolean> {
    const initialLength = this.taskRecords.length;
    this.taskRecords = this.taskRecords.filter(taskRecord => taskRecord.id !== id);
    const deleted = this.taskRecords.length !== initialLength;
    if (deleted) {
      this.saveToStorage();
    }
    return deleted;
  }

  // Utility method to get all data for backup purposes
  exportData(): any {
    return {
      projects: this.projects,
      configs: this.configs,
      taskRecords: this.taskRecords,
      operators: this.operators,
      sanitizers: this.sanitizers,
      sanitizerDetails: this.sanitizerDetails,
      opProfs: this.opProfs
    };
  }

  // Utility method to import data
  importData(data: any) {
    this.projects = data.projects || [];
    this.configs = data.configs || [];
    this.taskRecords = data.taskRecords || [];
    this.operators = data.operators || [];
    this.sanitizers = data.sanitizers || [];
    this.sanitizerDetails = data.sanitizerDetails || [];
    this.opProfs = data.opProfs || [];
    this.saveToStorage();
  }
}

export const db = new Database();