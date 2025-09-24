import { Node, Edge, Point } from "../types";
export interface GraphData {
    nodes: Node[];
    edges: Edge[];
}
export class GraphSource {
    data!: GraphData;

    constructor() {
        this.data = {
            nodes: [],
            edges: []
        };
    }

    setData(data: GraphData) {
        this.data = data;
    }

    generateTestData(nodeCount: number = 100000, edgeCount: number = 50000) {
        const nodes = this.generateRandomNodes(nodeCount);
        const edges = this.generateRandomEdges(nodes, edgeCount);
        this.setData({ nodes, edges });
    }

    private generateRandomNodes(count: number): Node[] {
        const nodes: Node[] = [];
        const colors = [
            "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7", "#DDA0DD",
            "#FF8A80", "#82B1FF", "#B9F6CA", "#FFD180", "#EA80FC", "#80D8FF"
        ];
        const strokeColors = [
            "#E53E3E", "#319795", "#3182CE", "#68D391", "#F6E05E", "#B794F6",
            "#FC8181", "#63B3ED", "#9AE6B4", "#FBD38D", "#D53F8C", "#4FD1C7"
        ];
        const nodeTypes = [
            "User", "Service", "Database", "API", "Cache", "Queue",
            "Worker", "Gateway", "Load Balancer", "Monitor", "Logger", "Auth"
        ];

        for (let i = 0; i < count; i++) {
            nodes.push({
                id: i,
                x: Math.random() * 8000,
                y: Math.random() * 8000,
                width: 60 + Math.random() * 40,
                height: 40 + Math.random() * 20,
                color: colors[Math.floor(Math.random() * colors.length)],
                strokeColor: strokeColors[Math.floor(Math.random() * strokeColors.length)],
                strokeWidth: 1,
                strokeDashArray: Math.random() > 0.5 ? [3, 3] : undefined,
                text: nodeTypes[Math.floor(Math.random() * nodeTypes.length)],
                opType: nodeTypes[Math.floor(Math.random() * nodeTypes.length)],
            });
        }
        return nodes;
    }

    private generateRandomEdges(nodes: Node[], count: number): Edge[] {
        const edges: Edge[] = [];
        for (let i = 0; i < count; i++) {
            const fromNode = nodes[Math.floor(Math.random() * nodes.length)];
            const toNode = nodes[Math.floor(Math.random() * nodes.length)];
            if (fromNode.id !== toNode.id) {
                const fromCenter = {
                    x: fromNode.x + fromNode.width / 2,
                    y: fromNode.y + fromNode.height / 2
                };
                const toCenter = {
                    x: toNode.x + toNode.width / 2,
                    y: toNode.y + toNode.height / 2
                };
                const midX = (fromCenter.x + toCenter.x) / 2;
                const midY = (fromCenter.y + toCenter.y) / 2;
                const offsetX = (Math.random() - 0.5) * 300;
                const offsetY = (Math.random() - 0.5) * 300;
                edges.push({
                    id: i,
                    fromNodeId: fromNode.id,
                    toNodeId: toNode.id,
                    points: [
                        fromCenter,
                        { x: midX + offsetX, y: midY + offsetY },
                        toCenter
                    ],
                    color: "#f88553",
                    width: 3
                });
            }
        }
        return edges;
    }
}
