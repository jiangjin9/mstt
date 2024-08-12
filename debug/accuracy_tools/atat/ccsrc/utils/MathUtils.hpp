#pragma once

#include <stdint.h>

namespace MindStudioDebugger {
namespace  MathUtils {

template <typename T>
T DivCeil(T v, T divisor);
template <typename T>
T Gcd(T a, T b);
template <typename T>
T Lcm(T a, T b);
template <typename T>
T AlignCeil(T v, T block);
}
}