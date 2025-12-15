/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import shaders from '../shaders';
import { Program } from './Program';

export class NodeProgram extends Program {
    private maxVertices: number = 100000;
    private uniformLoc: Record<string, WebGLUniformLocation | null> = {};

    initialize(): void {
        this.instanceBuffer = this.createBuffer(this.maxVertices * 14 * 4);
        const { vertexShader, fragmentShader } = shaders.node;
        this.program = this.createProgram(vertexShader, fragmentShader);
        const gl = this.gl;
        this.uniformLoc.uScale = gl.getUniformLocation(this.program, 'uScale');
        this.uniformLoc.uTranslate = gl.getUniformLocation(this.program, 'uTranslate');
        this.uniformLoc.uResolution = gl.getUniformLocation(this.program, 'uResolution');
        this.vao = gl.createVertexArray()!;
        gl.bindVertexArray(this.vao);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.instanceBuffer);
        const stride = 14 * 4;
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 2, gl.FLOAT, false, stride, 0);
        gl.vertexAttribDivisor(0, 1);
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1, 2, gl.FLOAT, false, stride, 8);
        gl.vertexAttribDivisor(1, 1);
        gl.enableVertexAttribArray(2);
        gl.vertexAttribPointer(2, 4, gl.FLOAT, false, stride, 16);
        gl.vertexAttribDivisor(2, 1);
        gl.enableVertexAttribArray(3);
        gl.vertexAttribPointer(3, 1, gl.FLOAT, false, stride, 32);
        gl.vertexAttribDivisor(3, 1);
        gl.enableVertexAttribArray(4);
        gl.vertexAttribPointer(4, 1, gl.FLOAT, false, stride, 36);
        gl.vertexAttribDivisor(4, 1);
        gl.enableVertexAttribArray(5);
        gl.vertexAttribPointer(5, 1, gl.FLOAT, false, stride, 40);
        gl.vertexAttribDivisor(5, 1);
        gl.enableVertexAttribArray(6);
        gl.vertexAttribPointer(6, 1, gl.FLOAT, false, stride, 44);
        gl.vertexAttribDivisor(6, 1);
        gl.enableVertexAttribArray(7);
        gl.vertexAttribPointer(7, 1, gl.FLOAT, false, stride, 48);
        gl.vertexAttribDivisor(7, 1);
        gl.enableVertexAttribArray(8);
        gl.vertexAttribPointer(8, 1, gl.FLOAT, false, stride, 52);
        gl.vertexAttribDivisor(8, 1);
        gl.bindVertexArray(null);
    }

    draw(params: { instanceCount: number, uniformData: Float32Array }): void {
        const gl = this.gl;
        const { instanceCount, uniformData } = params;
        gl.useProgram(this.program);
        gl.uniform2f(this.uniformLoc.uScale, uniformData[0], uniformData[1]);
        gl.uniform2f(this.uniformLoc.uTranslate, uniformData[8], uniformData[9]);
        gl.uniform2f(this.uniformLoc.uResolution, uniformData[12], uniformData[13]);
        gl.bindVertexArray(this.vao);
        gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, instanceCount);
        gl.bindVertexArray(null);
    }
}
