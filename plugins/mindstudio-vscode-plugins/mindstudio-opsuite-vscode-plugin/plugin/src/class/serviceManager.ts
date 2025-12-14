/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import * as cp from 'child_process';
import * as vscode from 'vscode';

let serviceManager: ServiceManager | null = null;

/**
 * Service Manager - Now only manages frontend service (if needed)
 * Backend service has been completely removed, all operations now happen directly in the extension
 */
export class ServiceManager implements vscode.Disposable {
    private frontendProcess: cp.ChildProcess | undefined;
    private frontendPort: number | undefined;
    public static: string | undefined;

    constructor(private context: vscode.ExtensionContext) {
        console.log('ServiceManager initialized (frontend only - no backend)');
        if (serviceManager) {
            return serviceManager
        }
        this.static = 'end'
        serviceManager = this;
    }

    /**
     * Start services - now no backend service is started
     */
    public async startServices() {
        console.log('Starting services (frontend only - no backend)...');
        try {
            // In the new architecture, we don't start any backend services
            // All database operations happen directly in the extension
            console.log('Services started (frontend only - no backend)');

            this.static = 'start'

            return {
                frontendPort: this.frontendPort || 3000,  // Frontend port if needed
                backendPort: null // No backend service anymore
            };
        } catch (error) {
            console.error('Starting services failed:', error);
            throw error;
        }
    }

    /**
     * Check backend health - not applicable in new architecture
     */
    public async checkBackendHealth(): Promise<boolean> {
        return true; // In the new architecture, we don't have a backend to check
    }

    /**
     * Stop all services
     */
    public stopServices(): void {
        console.log('Stopping services...');

        if (this.frontendProcess) {
            console.log('Stopping frontend service');
            this.frontendProcess.kill('SIGTERM');
            this.frontendProcess = undefined;
        }
        // No backend service to stop anymore
    }

    /**
     * Get backend service URL - not applicable in new architecture
     */
    public getBackendUrl(): string {
        // Return a placeholder since there's no backend
        return 'http://localhost:0';
    }

    /**
     * Get service status
     */
    public getServiceStatus(): { backend: string; frontend: string } {
        return {
            backend: 'Not running (removed)', // Backend service is completely removed
            frontend: this.frontendProcess ? 'Running' : 'Stopped'
        };
    }

    /**
     * Clean up resources
     */
    public dispose(): void {
        console.log('ServiceManager dispose');
        this.stopServices();
    }
}