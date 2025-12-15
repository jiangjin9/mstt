/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

// Database implementation that communicates with the plugin backend
// This replaces the in-memory database with plugin-based storage
import { pluginDb } from './PluginDatabase';

// Re-export the interfaces from the plugin database
export { 
  Project, 
  TConfig, 
  TaskRecord, 
  Operator, 
  Sanitizer, 
  SanitizerDetail, 
  OpProf 
} from './PluginDatabase';

// Use the plugin-based database as the main database
export const db = pluginDb;