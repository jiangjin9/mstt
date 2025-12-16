// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

import { useAtom } from 'jotai';
import { useEffect, useRef } from 'react';
import { translateAtom } from 'stores';

const easeInOutCubic = (t: number): number => t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;

export type StartAnimFunc = (target: Translate, duration?: number) => void

/**
 * Smooth animation for translation
 *
 * @returns {function} startAnimation - Animation controller function
 *
 * @example
 * const startAnimation = useAnimatedTranslate()
 *
 * // Trigger animation to position (200, 300) over 1.5 seconds
 * startAnimation({x: 200, y: 300}, 1500)
 * @param {Translate} target - Target Canvas Translate
 * @param {number} [duration=1000] - Animate duration in milliseconds
 *
 * @note Currently no global animation management, triggering this animation
 * while drag/scroll can lead to strange behavior.
 *
 * @see {@link easeInOutCubic} Easing function reference
 */
export const useAnimatedTranslate = (): StartAnimFunc => {
    const [{ x, y }, setTranslate] = useAtom(translateAtom);
    const animating = useRef(false);

    const startAnimation = (target: Translate, duration = 1000): void => {
        animating.current = true;
        const startTime = performance.now();

        const animate = (t: number): void => {
            if (!animating.current) { return; }

            const elapsed = t - startTime;
            const progress = easeInOutCubic(Math.min(elapsed / duration, 1));
            const newX = x + (target.x - x) * progress;
            const newY = y + (target.y - y) * progress;

            setTranslate({ x: newX, y: newY });

            if (progress < 1) { requestAnimationFrame(animate); }
            else { animating.current = false; }
        };

        requestAnimationFrame(animate);
    };

    useEffect(
        () => (): void => {
            animating.current = false;
        }, []
    );

    return startAnimation;
};
