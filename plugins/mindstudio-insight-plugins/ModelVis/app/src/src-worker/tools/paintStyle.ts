/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

export const DefaultStyle: GraphStyle = {
    layers: [
        {
            id: 'edges',
            type: 'edge',
            paint: {
                'edge-color': '#99CCC9',
                'edge-width': 2,
            }
        },
        {
            id: 'highlightEdges',
            type: 'edge',
            paint: {
                'edge-color': '#E0366A',
                'edge-width': 2,
            }
        },
        {
            id: 'nodes',
            type: 'node',
            paint: {
                'node-color': '#4CAF50',
                'node-stroke-color': '#2E7D32',
                'node-stroke-width': 3,
                'node-stroke-dasharray': [3, 3],
                'node-corner-radius': 0,
                'node-opacity': 0.2
            }
        },
        {
            id: 'highlightNodes',
            type: 'node',
            paint: {
                'node-color': '#4CAF50',
                'node-stroke-color': '#2E7D32',
                'node-stroke-width': 3,
                'node-stroke-dasharray': [3, 3],
                'node-corner-radius': 0,
                'node-opacity': 0.2
            }
        },
        {
            id: 'node-labels',
            type: 'text',
            paint: {
                'text-size': 12,
                'text-color-light': '#000000',
                'text-color-dark': '#ffffff',
                'text-opacity': 1
            }
        },
        {
            id: 'cluster',
            type: 'polygon',
            paint: {
                'edge-color-light': '#333333',
                'edge-color-dark': '#f8f8f8',
                'edge-width': 2,
            }
        },
        {
            id: 'fsg',
            type: 'polygon',
            paint: {
                'edge-color': '#6440B4',
                'edge-width': 3,
                'is-dashed': true,
            }
        },
    ]
};

export const mergeStyle = (style: GraphStyle): GraphStyle => ({
    layers: style.layers.map((layer, index) => {
        const defaultLayer =
            DefaultStyle.layers.find((l: any) => l.id === layer.id) ?? DefaultStyle.layers[index];
        return {
            ...defaultLayer,
            ...layer,
            paint: {
                ...defaultLayer?.paint,
                ...layer.paint
            }
        };
    })
});
