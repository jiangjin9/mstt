import { generateTestData } from "mock"
import { useEffect, useRef } from "react"
import { WebGL2Renderer } from "webgl2/WebGL2Renderer"

const WebGL2App = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const rendererRef = useRef<WebGL2Renderer | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const initRenderer = async () => {
      const renderer = new WebGL2Renderer(canvas)
      await renderer.initialize()
      rendererRef.current = renderer
      const graphData = generateTestData(10000, 200)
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

export default WebGL2App
