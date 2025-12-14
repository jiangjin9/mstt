/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

// In the new architecture, HTTP client functionality has been replaced with
// direct database operations. This file has been updated to serve as a
// placeholder to maintain import compatibility during the transition.
// Eventually, all references to this class should be replaced with
// direct database operations using ExtensionDatabase.

export interface RequestConfig {
  showLoading?: boolean;
  showError?: boolean;
  retryCount?: number;
  retryDelay?: number;
}

// 响应数据接口
export interface ResponseData<T = any> {
  code: number;
  message: string;
  data?: T;
  success: boolean;
}

class HttpClient {
  // This is now a placeholder class since HTTP calls are no longer used
  // All operations should use direct database calls instead of HTTP requests
  constructor() {
    console.warn('HttpClient is deprecated in new architecture. Use direct database operations instead.');
  }

  // Placeholder methods for compatibility
  async request<T = any>(config: RequestConfig): Promise<ResponseData<T>> {
    console.error('HTTP request attempted in new architecture. Use database operations instead.');
    return {
      code: 1,
      message: 'HTTP requests are not supported in this architecture',
      success: false
    };
  }

  async get<T = any>(url: string, params?: any, config?: RequestConfig): Promise<ResponseData<T>> {
    console.error('HTTP GET request attempted in new architecture. Use database operations instead.');
    return {
      code: 1,
      message: 'HTTP requests are not supported in this architecture',
      success: false
    };
  }

  async post<T = any>(url: string, data?: any, config?: RequestConfig): Promise<ResponseData<T>> {
    console.error('HTTP POST request attempted in new architecture. Use database operations instead.');
    return {
      code: 1,
      message: 'HTTP requests are not supported in this architecture',
      success: false
    };
  }

  async put<T = any>(url: string, data?: any, config?: RequestConfig): Promise<ResponseData<T>> {
    console.error('HTTP PUT request attempted in new architecture. Use database operations instead.');
    return {
      code: 1,
      message: 'HTTP requests are not supported in this architecture',
      success: false
    };
  }

  async delete<T = any>(url: string, params?: any, config?: RequestConfig): Promise<ResponseData<T>> {
    console.error('HTTP DELETE request attempted in new architecture. Use database operations instead.');
    return {
      code: 1,
      message: 'HTTP requests are not supported in this architecture',
      success: false
    };
  }
}

// Create default instance
export default HttpClient;