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

import { type StartAnimFunc, useAnimatedTranslate, useI18n } from 'hooks';
import { useAtomValue } from 'jotai';
import { joinCls } from 'libs';
import { dynamicNodesAtom, dynamicVisibleAtom, zoomAtom } from 'stores';
import { workerHighlight } from 'worker-apis';

const DynamicNodesBrowser = (): JSX.Element => {
    const visible = useAtomValue(dynamicVisibleAtom);
    const nodes = useAtomValue(dynamicNodesAtom);

    const t = useI18n();

    const startAnimation = useAnimatedTranslate();

    if (!visible) { return <></>; }

    return <div className={joinCls(
        'scrollbar absolute top-16 left-16 z-10 max-h-3/4 max-w-96',
        'flex flex-col gap-y-2 overflow-x-hidden rounded-xl',
        'bg-neutral-100 px-4 py-2.5 dark:bg-dark-light'
    )}>
        <h2 className="text-center font-medium">{t('dynamicOperator')}</h2>
        {nodes?.map(node =>
            <DynamicNodeCandidate
                key={node.id} node={node}
                startAnimation={startAnimation}
            />
        )}
    </div>;
};

type Props = {
    node: RenderNode
    startAnimation: StartAnimFunc
}

const DynamicNodeCandidate = ({ node, startAnimation }: Props): JSX.Element => {
    const { id, opType, x, y, width, height } = node;
    const zoom = useAtomValue(zoomAtom);

    const handleClick = (): void => {
        startAnimation({
            x: innerWidth / 2 - (x + width / 2) * zoom,
            y: innerHeight / 2 - (y + height / 2) * zoom
        }, 500);
        workerHighlight([{ type: 'node', data: node }]);
    };

    return <button
        type="button"
        className="rounded-sm bg-white px-2 py-1 dark:bg-dark-medium"
        onClick={handleClick}
    >
        {`${opType}(${id})`}
    </button>;
};

export default DynamicNodesBrowser;
