#pragma once

#include <Python.h>
#include <string>
#include <vector>
#include <map>

namespace MindStudioDebugger {
namespace  CPythonUtils {

using CustomGetAttrFuncType = PyObject* (*)(PyObject*);
PyObject* CustomGetAttr(const char* type, const std::map<const char*, CustomGetAttrFuncType>& getattrfuncMap,
                        PyObject* self, PyObject* name);

inline PyObject* TransCppObj2Py(const std::string& input)
{
    return PyUnicode_FromString(input.c_str());
}
inline PyObject* TransCppObj2Py(const char* input)
{
    return PyUnicode_FromString(input);
}
inline PyObject* TransCppObj2Py(const bool& input)
{
    return PyBool_FromLong(input);
}
inline PyObject* TransCppObj2Py(const uint32_t& input)
{
    return PyLong_FromUnsignedLong(input);
}
inline PyObject* TransCppObj2Py(const int32_t& input)
{
    return PyLong_FromLong(input);
}

template <typename T>
PyObject* TransCppObj2Py(const std::vector<T>& input)
{
    PyObject* ret = PyList_New(input.size());
    if (ret == nullptr) {
        return nullptr;
    }

    Py_ssize_t i = 0;
    for (const T& ele : input) {
        PyObject* o = TransCppObj2Py(ele);
        if (o == nullptr) {
            Py_DECREF(ret);
            return nullptr;
        }
        PyList_SetItem(ret, i, o);
        i++;
    }

    return ret;
}

template <typename T1, typename T2>
PyObject* TransCppObj2Py(const std::pair<T1, T2>& input)
{
    PyObject* ret = PyList_New(2);
    if (ret == nullptr) {
        return nullptr;
    }

    PyObject* first = TransCppObj2Py(input.first);
    if (first == nullptr) {
        Py_DECREF(ret);
        return nullptr;
    }

    PyObject* second = TransCppObj2Py(input.second);
    if (second == nullptr) {
        Py_DECREF(ret);
        Py_DECREF(first);
        return nullptr;
    }

    PyList_SetItem(ret, 0, first);
    PyList_SetItem(ret, 1, second);

    return ret;
}

}
}
