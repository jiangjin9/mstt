#pragma once

#define EXPORT_SYMBOL extern "C" __attribute__((visibility("default")))

#define ELE_IN_VECTOR(vec, ele) (std::find((vec).begin(), (vec).end(), (ele)) != (vec).end())