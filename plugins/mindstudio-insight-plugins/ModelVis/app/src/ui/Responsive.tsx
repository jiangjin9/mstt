import { type ReactNode, useEffect, useMemo, useRef, useState } from "react"

export type WindowSize = {
  width: number
  height: number
}

type Props = {
  children: (args: WindowSize) => ReactNode
  className?: string
}

export function Responsive({
                             children,
                             className
                           }: Props) {
  const ref = useRef<HTMLDivElement>(null!)

  const [state, setState] = useState<WindowSize>({ width: 0, height: 0 })

  const resize = useMemo(() => (incoming: WindowSize) => setState(incoming), [])

  useEffect(() => {
    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) resize({
        width: Math.floor(entry.contentRect.width),
        height: Math.floor(entry.contentRect.height)
      })
    })

    observer.observe(ref.current)

    return () => observer.disconnect()
  }, [resize])

  return <div ref={ref} className={className}>
    {children({ ...state })}
  </div>
}
