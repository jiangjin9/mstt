import { useEffect, useState } from "react"
import type { BackendType } from "shared"
import { detectSupportedBackends } from "shared/detection"
import WebGL2App from "./WebGL2App"
import WebGPUApp from "./WebGPUApp"

const App = () => {
  const [backend, setBackend] = useState<BackendType | null>(null)
  const [supported, setSupported] = useState<BackendType[]>([])

  useEffect(() => {
    const init = async () => {
      const backends = await detectSupportedBackends()
      setSupported(backends)
      if (backends.includes("webgpu")) setBackend("webgpu")
      else if (backends.includes("webgl2")) setBackend("webgl2")
    }
    init()
  }, [])

  return (
    <div style={{ width: "100%", height: "100%", position: "relative" }}>
      <div
        style={{
          position: "absolute",
          top: 10,
          right: 70,
          zIndex: 1000,
          display: "flex",
          gap: 10,
          padding: 10,
          background: "rgba(255, 255, 255, 0.9)",
          borderRadius: 8,
          boxShadow: "0 2px 8px rgba(0,0,0,0.1)"
        }}
      >
        {supported.map(b => (
          <button
            type="button"
            key={b}
            onClick={() => setBackend(b)}
            style={{
              padding: "8px 16px",
              border: "1px solid #ddd",
              borderRadius: 4,
              background: backend === b ? "#4ECDC4" : "white",
              color: backend === b ? "white" : "#333",
              cursor: "pointer",
              fontWeight: backend === b ? "bold" : "normal"
            }}
          >
            {b.toUpperCase()}
          </button>
        ))}
      </div>
      {backend === "webgpu" ? <WebGPUApp key="webgpu" /> : <WebGL2App key="webgl2" />}
    </div>
  )
}

export default App
