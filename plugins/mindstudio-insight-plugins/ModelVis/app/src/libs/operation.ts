/**
 * `Add` or `Sub` two numbers with a specified precision.
 *
 * These function exists because `JavaScript` cannot accurately represent decimal
 * numbers, which can lead to `precision issues` when performing addition
 * operations. By scaling both numbers by the same precision factor before adding
 * them, and then scaling them back down, precision errors can be reduced.
 *
 * # Parameters
 * @precision: scaling factor
 */
export const add = (lhs: number, rhs: number, precision = 10) =>
	(lhs * precision + rhs * precision) / precision

export const sub = (lhs: number, rhs: number, precision = 10) =>
	(lhs * precision - rhs * precision) / precision
