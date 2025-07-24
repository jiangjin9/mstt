import { homedir } from "node:os"
import { join } from "node:path"
import { layout as layoutAlg } from "./dagre.js"

const CACHE_FOLDER = join(homedir(), ".llm_visual")
const RS_PATH = join(CACHE_FOLDER, "rs.json")

const RsData = await Bun.file(RS_PATH).json()

// 获取命令行参数
const args = process.argv.slice(2);
const parseName = args[0];

main();

function main() {
    if (RsData.name === parseName) {
        parse(RsData);
        return;
    }
    recursive_parse_single_graph(RsData);
}

async function recursive_parse_single_graph(model) {
    if (model.subgraphes === undefined) {
        return false;
    }
    if (model.subgraphes[parseName] !== undefined) {
        await parse(model.subgraphes[parseName]);
        return true;
    }
    for (let subgraph of Object.values(model.subgraphes)) {
        if (await recursive_parse_single_graph(subgraph)) {
            return true;
        }
    }
    return false;
}

async function parse(model) {
    const {nodes: rawNodes, edges: rawEdges} = model

    const nodes = []
    const edges = []

    for (const node of Object.values(rawNodes)) {
        const n = {
            v: node.name,
            width: 100,
            height: 30,
            opType: node.opType,
            parent: null, // 图的父图，已不传多图嵌套的情况，因此始终为 null
        }

        if (node.tensors) n.tensors = node.tensors

        nodes.push(n)
    }

    for (const [source, target] of rawEdges) {
        if (rawNodes[source] && rawNodes[target]) {
            edges.push({
                v: source,
                w: target,
            })
        }
    }

    layoutAlg(nodes, edges, {nodesep: 20.0, edgesep: 20.0, ranksep: 20.0}, {})

    const final = {
        nodes: [],
        edges: []
    }

    for (const node of nodes) {
        final.nodes.push({
            id: node.v,
            opType: node.opType,
            x: node.x - node.width / 2,
            y: node.y - node.height / 2,
            width: node.width,
            height: node.height
        })
    }

    for (const edge of edges) {
        final.edges.push({
            source: edge.v,
            target: edge.w,
            points: edge.points
        })
    }

    const TS_PATH = join(CACHE_FOLDER, "ts.json")

    await Bun.write(TS_PATH, JSON.stringify(final))
}
