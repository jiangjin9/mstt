import {describe, beforeEach, it, expect} from "bun:test"
import { EnergyLayout, lineLen2D, cornersAndCenter } from './energy';

describe('EnergyLayout', () => {
    let energyLayout: EnergyLayout;

    beforeEach(() => {
        const blocks: BoundingRect[] = [
            { x: 0, y: 0, width: 50, height: 50 },
            { x: 60, y: 60, width: 50, height: 50 },
            { x: 120, y: 120, width: 50, height: 50 },
        ];
        const canvasWidth = 300;
        const canvasHeight = 300;
        energyLayout = new EnergyLayout(blocks, canvasWidth, canvasHeight);
    });

    describe('calcPairEnergy', () => {
        it('should calculate energy for overlapping blocks', () => {
            const bbox1: BoundingRect = { x: 0, y: 0, width: 50, height: 50 };
            const bbox2: BoundingRect = { x: 25, y: 25, width: 50, height: 50 };
            expect(energyLayout.calcPairEnergy(bbox1, bbox2)).toBeGreaterThan(0);
        });

        it('should calculate energy for non-overlapping blocks', () => {
            const bbox1: BoundingRect = { x: 0, y: 0, width: 50, height: 50 };
            const bbox2: BoundingRect = { x: 60, y: 60, width: 50, height: 50 };
            expect(energyLayout.calcPairEnergy(bbox1, bbox2)).toBeGreaterThan(0);
        });

        it('should handle linked blocks correctly', () => {
            const bbox1: BoundingRect = { x: 0, y: 0, width: 50, height: 50 };
            const bbox2: BoundingRect = { x: 60, y: 60, width: 50, height: 50 };
            expect(energyLayout.calcPairEnergy(bbox1, bbox2, true)).toBeGreaterThan(0);
        });
    });

    describe('calcEnergy', () => {
        it('should calculate total energy for all blocks', () => {
            expect(energyLayout.calcEnergy()).toBeGreaterThan(0);
        });

        it('should return high energy for blocks outside canvas', () => {
            const blocks: BoundingRect[] = [{ x: -100, y: -100, width: 50, height: 50 }];
            const energyLayout = new EnergyLayout(blocks, 300, 300);
            expect(energyLayout.calcEnergy()).toBeGreaterThan(1000000000000);
        });
    });

    describe('calcBlockEnergy', () => {
        it('should calculate energy for a single block', () => {
            expect(energyLayout.calcBlockEnergy(0)).toBeGreaterThan(0);
        });

        it('should return high energy for block outside canvas', () => {
            const blocks: BoundingRect[] = [{ x: -100, y: -100, width: 50, height: 50 }];
            const energyLayout = new EnergyLayout(blocks, 300, 300);
            expect(energyLayout.calcBlockEnergy(0)).toBe(1000000000000);
        });
    });

    describe('shuffle', () => {
        it('should shuffle blocks to reduce energy', () => {
            const initialEnergy = energyLayout.calcEnergy();
            energyLayout.shuffle();
            const shuffledEnergy = energyLayout.calcEnergy();
            expect(shuffledEnergy).toBeLessThanOrEqual(initialEnergy);
        });
    });

    describe('prepareLayout', () => {
        it('should initialize blocks in the center', () => {
            energyLayout.prepareLayout();
            expect(energyLayout.blocks.every(block => block.x === 75 && block.y === 75)).toBe(true);
        });

        it('should adjust cell sizes based on block sizes', () => {
            energyLayout.prepareLayout();
            expect(energyLayout.cellWidth).toBeCloseTo(55);
            expect(energyLayout.cellHeight).toBe(50);
        });
    });

    describe('layout', () => {
        it('should perform layout with given attempts', () => {
            energyLayout.layout(10);
            expect(energyLayout.minEnergy).toBeLessThan(Number.POSITIVE_INFINITY);
        });
    });
});

describe('Helper Functions', () => {
    describe('lineLen2D', () => {
        it('should calculate correct Euclidean distance', () => {
            expect(lineLen2D(0, 0, 3, 4)).toBe(5);
        });
    });

    describe('cornersAndCenter', () => {
        it('should return correct corner and center coordinates', () => {
            const bbox: BoundingRect = { x: 0, y: 0, width: 50, height: 50 };
            expect(cornersAndCenter(bbox)).toEqual([0, 0, 50, 50, 25, 25]);
        });
    });
});
