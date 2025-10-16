import type { GraphStyle } from "shared"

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
        "node-corner-radius": 0,
        "node-opacity": 0.2
      }
    },
    {
      id: "node-labels",
      type: "text",
      paint: {
        "text-size": 12,
        "text-color": "#111111",
        "text-opacity": 1.0
      }
    }
  ]
}

export const mergeStyle = (style: GraphStyle): GraphStyle => ({
  layers: style.layers.map((layer, index) => {
    const defaultLayer =
      DefaultStyle.layers.find((l: any) => l.id === layer.id) ?? DefaultStyle.layers[index]
    return {
      ...defaultLayer,
      ...layer,
      paint: {
        ...defaultLayer?.paint,
        ...layer.paint
      }
    }
  })
})
