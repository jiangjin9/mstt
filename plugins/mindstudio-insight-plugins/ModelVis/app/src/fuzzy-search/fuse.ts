type FuzzOptions = {
    threshold: number
}

class Fuzzy<T> {
    data: T[]
    options: FuzzOptions

    constructor(data: T[], options: FuzzOptions) {
        this.data = data
        this.options = options
    }
}

export default Fuzzy
