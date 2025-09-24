import { GraphStyle } from "../types";
export const DefaultStyle: GraphStyle = {
    layers: [
        {
            id: "edges",
            type: "edge",
            paint: {
                "edge-color": "#666666",
                "edge-width": 2,
                "edge-opacity": 0.8
            }
        },
        {
            id: "nodes",
            type: "node",
            paint: {
                "node-color": "#4CAF50",
                "node-stroke-color": "#2E7D32",
                "node-stroke-width": 3,
                "node-stroke-dasharray": [3, 3],
                "node-opacity": 1.0
            }
        },
        {
            id: "node-labels",
            type: "text",
            layout: {
                "text-field": "{text}",
                "text-size": 14
            },
            paint: {
                "text-color": "#111111",
                "text-opacity": 1.0
            }
        }
    ]
};
