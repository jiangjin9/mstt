/**
 * Copyright (c) 2024 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import { MIBase } from "./mi_base";
import backendGlobal from '../utils/backend_global';
import { MemoryReference } from "../debug_session/memory";

export class MsdebugMI extends MIBase {

	async readMemoryRequest(memoryReference:MemoryReference, offset: number, count: number): Promise<any> {
		if (this.isHostState() || (!this.isHostState() && memoryReference.memoryLocation == 'HOST')) {
			return this.examineMemory4Host(parseInt(memoryReference.address), offset, count, memoryReference.memoryLocation);
		}
		
		return this.examineMemory4Kernel(memoryReference, offset, count);

	}

	async examineMemory4Host(originalAddress: number, offset: number, count: number, varType: string): Promise<any> {
		let address = updateAddress(originalAddress, offset, 16);
		return new Promise((resolve, reject) => {
			this.sendCliCommand(`x/${count}xb ${address} --force`).then((result) => {
				resolve(this.parseExmaineMemoryCLIResultToStr(result.response, 2, varType));
			}, reject);
		});
	}

	async examineMemory4Kernel(memoryReference:MemoryReference, offset: number, count: number): Promise<any> {
		let originalAddress:number = parseInt(memoryReference.address);
		let address: string;

		if (memoryReference.memoryLocation == 'UB') {
			address = updateAddress(originalAddress, offset, 10);
		} else {
			address = updateAddress(originalAddress, offset, 16);
		}

		let querySize = Math.min(count, parseInt(memoryReference.dataLength) - offset);

		let cmd = `x -m ${memoryReference.memoryLocation} -f ${memoryReference.dataType} ${address} -s ${querySize} -c 1`;

		if (parseInt(memoryReference.dataLength) > 1024) {
			cmd += ' --force';
		}

		return new Promise((resolve, reject) => {
			this.sendCliCommand(cmd)
				.then((result) => {
					resolve(this.parseExmaineMemoryCLIResultToStr(result.getResult('result'), 2, memoryReference.memoryLocation));
				}, reject);
		});
	}

	isHostState(): boolean {
		return !backendGlobal.kernel.isNpu;
	}

	parseExmaineMemoryCLIResultToStr(input: string, hexLength: number, memoryLocation: string): string {
		if (input == undefined || input.length == 0) {
			return '';
		}
		if (this.isHostState() || memoryLocation == 'HOST') {
			return this.parseMemoryToStrWhenHostState(input, hexLength);
		}
		return this.parseMemoryToStrWhenKernelState4Uint8(input, memoryLocation);
	}

	parseMemoryToStrWhenHostState(input: string, hexLength: number): string {
		const parts = input.split(/ |\n/);
		const hexRegx = new RegExp('^0x[\\da-f]{' + hexLength + '}$');
		let result = '';
		for (const part of parts) {
			if (hexRegx.test(part)) {
				result += part.slice(2);
			}
		}
		return result;
	}

	parseMemoryToStrWhenKernelState4Hex(input: string, memoryLocation: string): string {
		let regex;
		let from;
		if (memoryLocation == 'UB') {
			regex = /^0x[0-9a-f]{8}: 0x[0-9a-f]+/;
			from = 14;
		} else {
			regex = /^0x[0-9a-f]{12}: 0x[0-9a-f]+/;
			from = 18;
		}
		if (input.match(regex)) {
			return input.substring(from, input.length - 1);
		}
		return input;
	}

	parseMemoryToStrWhenKernelState4Uint8(input: string, memoryLocation: string): string {
		let regex;
		let from;
		if (memoryLocation == 'UB') {
			regex = /^0x[0-9a-f]{8}:\s\{.*\}/;
			from = 13;
		} else {
			regex = /^0x[0-9a-f]{12}:\s\{.*\}/;
			from = 17;
		}
		let end = input.length - 3;
		let hexAndSpaceStr;
		let ret = input;
		if (input.match(regex)) {
			hexAndSpaceStr = input.substring(from, end);
			ret = hexAndSpaceStr.replace(/0x/g, '');
		}
		return ret;
	}
}

function updateAddress(address: number, offset: number, addressNumberSystem: number): string {
	let res: string;
	if (addressNumberSystem == 16) {
		res = '0x' + (address + offset).toString(16).padStart(16, '0');
	} else if (addressNumberSystem == 10) {
		res = address + offset + '';
	} else {
		throw new Error('Not support.');
	}
	return res;
}