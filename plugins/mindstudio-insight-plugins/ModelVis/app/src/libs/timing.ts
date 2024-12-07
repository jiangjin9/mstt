export const timing = (name: string, func: () => void) => {
    const start = performance.now()

    func()

    const end = performance.now()
    const duration = end - start

    console.log(`${name} took ${duration.toFixed(2)}ms`)
}
