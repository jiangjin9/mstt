import { clamp } from "./math"

/**
 * Generates a 32-bit hash function based on the given string.
 * @param str The input string to seed the hash function.
 * @returns A function that generates a new 32-bit hash value each time it is called.
 */
const xmur3 = (str: string): () => number => {
    let h = 1779033703 ^ str.length
    for (let i = 0; i < str.length; i++) {
        h = Math.imul(h ^ str.charCodeAt(i), 3432918353)
        h = (h << 13) | (h >>> 19)
    }

    return () => {
        h = Math.imul(h ^ (h >>> 16), 2246822507)
        h = Math.imul(h ^ (h >>> 13), 3266489909)
        return (h ^= h >>> 16) >>> 0
    }
}

/**
 * Generates a pseudo-random number generator using the SFC32 algorithm.
 * @param a Initial state value.
 * @param b Initial state value.
 * @param c Initial state value.
 * @param d Initial state value.
 * @returns A function that generates a pseudo-random number in the range [0, 1).
 */
function sfc32(a: number, b: number, c: number, d: number): () => number {
    return () => {
        a >>>= 0
        b >>>= 0
        c >>>= 0
        d >>>= 0
        let t = (a + b) | 0
        a = b ^ (b >>> 9)
        b = (c + (c << 3)) | 0
        c = (c << 21) | (c >>> 11)
        d = (d + 1) | 0
        t = (t + d) | 0
        c = (c + t) | 0
        return (t >>> 0) / 4294967296
    }
}

/**
 * Type alias for a uniform distribution random number generator.
 */
type UniformDistGenerator = () => number

/**
 * Creates a uniform distribution random number generator with an optional seed.
 * @param seed Optional seed string. If not provided, a random seed will be used.
 * @returns A function that generates a pseudo-random number in the range [0, 1).
 */
function randomGen(seed?: string): UniformDistGenerator {
    const seeder = xmur3(seed ?? Math.random().toString())
    return sfc32(seeder(), seeder(), seeder(), seeder())
}

/**
 * Class for generating various types of random numbers.
 */
export class Random {
    private readonly random: UniformDistGenerator

    /**
     * Constructor for the Random class.
     * @param seed Optional seed number. If not provided, a random seed will be used.
     */
    constructor(seed?: number) {
        this.random = randomGen(seed?.toString())
    }

    /**
     * Generates a normally distributed random number.
     * @returns A normally distributed random number.
     */
    public normal(): number {
        const x = this.random()
        const y = this.random()
        return Math.sqrt(-2 * Math.log(x)) * Math.cos(2 * Math.PI * y)
    }

    /**
     * Generates a random integer within a specified range.
     * @param min The minimum value (inclusive).
     * @param max The maximum value (inclusive).
     * @returns A random integer within the specified range.
     */
    public randint(min: number, max: number): number {
        return clamp(Math.floor(this.random() * (max - min) + min), min, max - 1)
    }
}
