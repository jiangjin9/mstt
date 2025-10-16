import type { LayerData } from "./types"

export type SelectionOptions = {
  multiSelect?: boolean
}

export class SelectionManager {
  private selectedNodeIds = new Set<number>()
  private selectedEdgeIds = new Set<number>()
  private hoveredNodeId: number | null = null
  private hoveredEdgeId: number | null = null
  private options: SelectionOptions

  constructor(options: SelectionOptions = {}) {
    this.options = {
      multiSelect: false,
      ...options
    }
  }

  selectNode(id: number, multiSelect = this.options.multiSelect) {
    if (!multiSelect) {
      this.selectedNodeIds.clear()
      this.selectedEdgeIds.clear()
    }
    this.selectedNodeIds.add(id)
    console.log(
      `[Selection] Node selected: ${id}`,
      `Total selected nodes: ${this.selectedNodeIds.size}`
    )
  }

  deselectNode(id: number) {
    this.selectedNodeIds.delete(id)
    console.log(
      `[Selection] Node deselected: ${id}`,
      `Total selected nodes: ${this.selectedNodeIds.size}`
    )
  }

  selectEdge(id: number, multiSelect = this.options.multiSelect) {
    if (!multiSelect) {
      this.selectedNodeIds.clear()
      this.selectedEdgeIds.clear()
    }
    this.selectedEdgeIds.add(id)
    console.log(
      `[Selection] Edge selected: ${id}`,
      `Total selected edges: ${this.selectedEdgeIds.size}`
    )
  }

  deselectEdge(id: number) {
    this.selectedEdgeIds.delete(id)
    console.log(
      `[Selection] Edge deselected: ${id}`,
      `Total selected edges: ${this.selectedEdgeIds.size}`
    )
  }

  toggleNode(id: number) {
    if (this.selectedNodeIds.has(id)) this.deselectNode(id)
    else this.selectNode(id, true)
  }

  toggleEdge(id: number) {
    if (this.selectedEdgeIds.has(id)) this.deselectEdge(id)
    else this.selectEdge(id, true)
  }

  clear() {
    this.selectedNodeIds.clear()
    this.selectedEdgeIds.clear()
    console.log("[Selection] All selections cleared")
  }

  setHoveredNode(id: number | null) {
    this.hoveredNodeId = id
  }

  setHoveredEdge(id: number | null) {
    this.hoveredEdgeId = id
  }

  isNodeSelected(id: number): boolean {
    return this.selectedNodeIds.has(id)
  }

  isEdgeSelected(id: number): boolean {
    return this.selectedEdgeIds.has(id)
  }

  isNodeHovered(id: number): boolean {
    return this.hoveredNodeId === id
  }

  isEdgeHovered(id: number): boolean {
    return this.hoveredEdgeId === id
  }

  getSelectedNodeIds(): number[] {
    return Array.from(this.selectedNodeIds)
  }

  getSelectedEdgeIds(): number[] {
    return Array.from(this.selectedEdgeIds)
  }

  applyToData(data: LayerData) {
    for (const node of data.nodes) {
      node.selected = this.isNodeSelected(node.id)
      node.hovered = this.isNodeHovered(node.id)
    }
    for (const edge of data.edges) {
      edge.selected = this.isEdgeSelected(edge.id)
      edge.hovered = this.isEdgeHovered(edge.id)
    }
  }

  getHoveredNodeId(): number | null {
    return this.hoveredNodeId
  }

  getHoveredEdgeId(): number | null {
    return this.hoveredEdgeId
  }
}
