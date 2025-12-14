<!--
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree. -->

<script setup>
import { ref, onMounted } from "vue";
import { message } from "../../../untils/Message";

const projectSettingsForm = ref({
  ascend_env_script: ""
});

const loading = ref(false);

// Load project settings when component mounts
onMounted(() => {
  loadProjectSettings();
});

const loadProjectSettings = async () => {
  loading.value = true;

  try {
    // Get current project ID first
    message.sendMessageToParent({
      command: 'vscodeGetProjectId'
    });

    // Listen for project ID response
    const getProjectIdItem = {
      command: 'iframeSetProjectId',
      callback: async (message) => {
        const projectId = message.data;
        if (projectId) {
          // Get the project details from the extension
          message.sendMessageToParent({
            command: 'vscodeGetProjectDetails',
            data: { projectId: parseInt(projectId) }
          });

          // Listen for project details response
          const getProjectDetailsItem = {
            command: 'iframeSetProjectDetails',
            callback: (detailsMessage) => {
              const projectDetails = detailsMessage.data;
              if (projectDetails && projectDetails.ascend_env_script) {
                projectSettingsForm.value.ascend_env_script = projectDetails.ascend_env_script;
              } else {
                projectSettingsForm.value.ascend_env_script = "";
              }
              loading.value = false;
            }
          };

          message.addMessageListener(getProjectDetailsItem);
        } else {
          loading.value = false;
        }
      }
    };

    message.addMessageListener(getProjectIdItem);
  } catch (error) {
    console.error('Error loading project settings:', error);
    loading.value = false;
  }
};

const saveProjectSettings = async () => {
  loading.value = true;

  try {
    // Get project ID first
    message.sendMessageToParent({
      command: 'vscodeGetProjectId'
    });

    const getProjectIdItem = {
      command: 'iframeSetProjectId',
      callback: async (message) => {
        const projectId = message.data;
        if (projectId) {
          // Update project in database with new ascend_env_script
          message.sendMessageToParent({
            command: 'vscodeUpdateProjectSettings',
            data: {
              projectId: parseInt(projectId),
              ascend_env_script: projectSettingsForm.value.ascend_env_script
            }
          });

          // Notify user of success
          window.parent.postMessage({
            command: 'info',
            text: '项目设置保存成功'
          }, '*');
        }
        loading.value = false;
      }
    };

    message.addMessageListener(getProjectIdItem);
  } catch (error) {
    console.error('Error saving project settings:', error);
    window.parent.postMessage({
      command: 'alert',
      text: '项目设置保存失败: ' + error.message
    }, '*');
    loading.value = false;
  }
};

defineExpose({
  loadProjectSettings
});
</script>

<template>
  <div class="project-settings">
    <div class="section">
      <h3>项目环境设置</h3>
      <div class="form-item">
        <label>Ascend环境脚本</label>
        <a-input
          v-model:value="projectSettingsForm.ascend_env_script"
          placeholder="请输入Ascend环境配置脚本路径，如：/home/user/ascend_env.sh"
        />
        <div class="form-help">
          用于配置Ascend开发环境的shell脚本路径
        </div>
      </div>

      <div class="button-group">
        <a-button
          type="primary"
          @click="saveProjectSettings"
          :loading="loading"
        >
          保存设置
        </a-button>
        <a-button @click="loadProjectSettings">
          刷新
        </a-button>
      </div>
    </div>
  </div>
</template>

<style lang="less" scoped>
.project-settings {
  .section {
    margin-bottom: 30px;

    h3 {
      font-size: 16px;
      font-weight: 600;
      margin-bottom: 16px;
      color: #ffffff;
    }

    .form-item {
      margin-bottom: 20px;

      label {
        display: block;
        margin-bottom: 8px;
        font-weight: 500;
        color: #ffffff;
      }

      .form-help {
        font-size: 12px;
        color: #aaa;
        margin-top: 4px;
      }
    }

    .button-group {
      margin-top: 20px;

      .ant-btn {
        margin-right: 10px;
      }
    }
  }
}
</style>