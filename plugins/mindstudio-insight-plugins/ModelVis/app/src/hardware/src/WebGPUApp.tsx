import { generateTestData } from "mock"
import { useEffect, useRef } from "react"
import { WebGPURenderer } from "webgpu/WebGPURenderer"

const WebGPUApp = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const rendererRef = useRef<WebGPURenderer | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const initRenderer = async () => {
      const renderer = new WebGPURenderer(canvas)
      await renderer.initialize()
      rendererRef.current = renderer
      const graphData = generateTestData(30000, 200)
      renderer.setData(graphData).fitBounds()
    }
    initRenderer()
    return () => rendererRef.current?.destroy()
  }, [])

  return (
    <div style={{ width: "100%", height: "100%", position: "relative", background: "#f0f0f0" }}>
      <canvas
        ref={canvasRef}
        style={{
          width: "100%",
          height: "100%",
          display: "block",
          cursor: "grab",
          touchAction: "none"
        }}
      />
    </div>
  )
}

export default WebGPUApp
