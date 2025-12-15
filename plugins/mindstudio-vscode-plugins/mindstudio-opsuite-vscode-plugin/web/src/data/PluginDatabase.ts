// Plugin-based database implementation for frontend
// Communicates with plugin to store/retrieve data

interface Project {
  id?: number;
  project_name: string;
  project_path: string;
  ascend_env_script?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

interface TConfig {
  id?: number;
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
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

interface Operator {
  id?: number;
  project_id: number;
  op_class?: string;
  op_name: string;
  op_type: string;
  op_path?: string;
  ascend_env_script?: string;
  examples?: string;
  create_by?: string;
  create_time?: string;
  update_by?: string;
  update_time?: string;
}

interface TaskRecord {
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

interface Sanitizer {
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

interface SanitizerDetail {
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

interface OpProf {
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

// Interface for database operations that communicates with plugin
export class PluginDatabase {
  // Project operations
  async createProject(project: Omit<Project, 'id' | 'create_time' | 'update_time'>): Promise<Project> {
    const result = await this.sendMessageToPlugin('createProject', project);
    return result.data;
  }

  async getProjectById(id: number): Promise<Project | undefined> {
    const result = await this.sendMessageToPlugin('getProjectById', { id });
    return result.data;
  }

  async getProjectByPath(path: string): Promise<Project | undefined> {
    const result = await this.sendMessageToPlugin('getProjectByPath', { path });
    return result.data;
  }

  async updateProject(id: number | undefined, updates: Partial<Project>): Promise<Project | undefined> {
    const result = await this.sendMessageToPlugin('updateProject', { id, updates });
    return result.data;
  }

  async deleteProject(id: number | undefined): Promise<boolean> {
    const result = await this.sendMessageToPlugin('deleteProject', { id });
    return result.data;
  }

  async getAllProjects(): Promise<Project[]> {
    const result = await this.sendMessageToPlugin('getAllProjects', {});
    return result.data;
  }

  // Config operations
  async createConfig(config: Omit<TConfig, 'id' | 'create_time' | 'update_time'>): Promise<TConfig> {
    const result = await this.sendMessageToPlugin('createConfig', config);
    return result.data;
  }

  async getConfigById(id: number): Promise<TConfig | undefined> {
    const result = await this.sendMessageToPlugin('getConfigById', { id });
    return result.data;
  }

  async getConfigsByProjectId(projectId: number): Promise<TConfig[]> {
    const result = await this.sendMessageToPlugin('getConfigsByProjectId', { projectId });
    return result.data;
  }

  async updateConfig(id: number, updates: Partial<TConfig>): Promise<TConfig | undefined> {
    const result = await this.sendMessageToPlugin('updateConfig', { id, updates });
    return result.data;
  }

  async deleteConfig(id: number): Promise<boolean> {
    const result = await this.sendMessageToPlugin('deleteConfig', { id });
    return result.data;
  }

  // Operator operations
  async createOperator(operator: Omit<Operator, 'id' | 'create_time' | 'update_time'>): Promise<Operator> {
    const result = await this.sendMessageToPlugin('createOperator', operator);
    return result.data;
  }

  async getOperatorById(id: number): Promise<Operator | undefined> {
    const result = await this.sendMessageToPlugin('getOperatorById', { id });
    return result.data;
  }

  async getOperatorsByProjectId(projectId: number): Promise<Operator[]> {
    const result = await this.sendMessageToPlugin('getOperatorsByProjectId', { projectId });
    return result.data;
  }

  async updateOperator(id: number, updates: Partial<Operator>): Promise<Operator | undefined> {
    const result = await this.sendMessageToPlugin('updateOperator', { id, updates });
    return result.data;
  }

  async deleteOperator(id: number): Promise<boolean> {
    const result = await this.sendMessageToPlugin('deleteOperator', { id });
    return result.data;
  }

  // Utility methods
  async exportData(): Promise<any> {
    const result = await this.sendMessageToPlugin('exportData', {});
    return result.data;
  }

  async importData(data: any): Promise<void> {
    await this.sendMessageToPlugin('importData', { data });
  }

  // Helper method to send messages to the plugin
  private sendMessageToPlugin(command: string, data: any): Promise<any> {
    return new Promise((resolve, reject) => {
      const messageId = `db_msg_${Date.now()}_${Math.random()}`;
      
      // Listen for the response
      const responseListener = (event: MessageEvent) => {
        if (event.data && event.data.messageId === `${messageId}_response`) {
          window.removeEventListener('message', responseListener);
          if (event.data.success) {
            resolve(event.data.result);
          } else {
            reject(new Error(event.data.error || 'Database operation failed'));
          }
        }
      };
      
      window.addEventListener('message', responseListener);
      
      // Send the message to parent (plugin)
      window.parent.postMessage({
        command: `vscode_db_${command}`,
        data,
        messageId
      }, '*');
      
      // Set timeout to reject if no response
      setTimeout(() => {
        window.removeEventListener('message', responseListener);
        reject(new Error('Timeout waiting for database operation response'));
      }, 10000); // 10 second timeout
    });
  }
}

export const pluginDb = new PluginDatabase();

// Export interfaces for compatibility
export { Project, TConfig, Operator, TaskRecord, Sanitizer, SanitizerDetail, OpProf };