#include <stdint.h>

namespace MindStudioDebugger {
namespace  MathUtils {

template <typename T>
T Gcd(T a, T b) {
    if (b == 0) {
        return 0;
    }
    T c = b;
    while (a % b != 0) {
        c = a % b;
        a = b;
        b = c;
    }
    return c;
}

template <typename T>
T Lcm(T a, T b) {
    if (b == 0) {
        return 0;
    }
    T ret = (a * b) / (Gcd(a, b));
    return ret;
}

template <typename T>
T DivCeil(T v, T divisor) {
    if (divisor == 0) {
        return 0;
    }
    return (v + divisor - 1) / divisor;
}

template <typename T>
T AlignCeil(T v, T block) {
  return DivCeil(v, block) * block;
}

}
}