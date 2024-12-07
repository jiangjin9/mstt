import Fuse, { type IFuseOptions } from "fuse.js"

const options: IFuseOptions<RenderNode | RenderEdge> = {
    shouldSort: true,
    threshold: 0.6,
    location: 0,
    minMatchCharLength: 1,
    includeMatches: true,
    keys: ["id", "head.id", "tail.id"]
}

export const fuse = new Fuse<RenderNode>([], options)
