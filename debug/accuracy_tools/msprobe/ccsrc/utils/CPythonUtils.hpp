#pragma once

#include <Python.h>
#include <string>
#include <vector>
#include <map>
#include <cstddef>
#include <utility>
#include <stdexcept>

namespace MindStudioDebugger {
namespace  CPythonUtils {

using CustomGetAttrFuncType = PyObject* (*)(PyObject*);
PyObject* CustomGetAttr(const char* type, const std::map<const char*, CustomGetAttrFuncType>& getattrfuncMap,
                        PyObject* self, PyObject* name);

/* 使用TransCppObj2Py/TransPyObj2Cpp将对象在python格式和cpp格式之间转换，支持转换的数据类型有：
 * -------------------------------------------
 * |  python 类型             |  cpp 类型     |
 * |  str/支持str转换的对象    |  string/char* |
 * |  int                     |  int/uint     |
 * |  float                   |  double       |
 * |  bool/支持bool转换的对象  |  bool         |
 * |  None                    |  nullptr_t    |
 * |  可迭代对象(list等)       |  vector<>     |
 * -------------------------------------------
 */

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
inline PyObject* TransCppObj2Py(const double& input)
{
    return PyFloat_FromDouble(input);
}
inline PyObject* TransCppObj2Py(const nullptr_t& input)
{
    Py_INCREF(Py_None);
    return Py_None;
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

template<typename T>
T TransPyObj2Cpp(PyObject* input) {
    throw std::logic_error("Transplation not implemented.");
}

/* python侧使用msprobe_c.CPythonAgent，cpp侧使用下面的函数，进行python<--->cpp代码交互 */
int32_t RegisterPythonObject(const std::string& name, PyObject* obj);
void UnRegisterPythonObject(const std::string& name);
bool IsPyObjRegistered(const std::string& name);
PyObject* GetRegisteredPyObjPtr(const std::string& name);

/* 获取已注册的python对象，找不到时抛出异常，自动转换为cpp类型T */
template<typename T>
T GetRegisteredPyItem(const std::string& name)
{
    if constexpr (std::is_same<T, PyObject*>::value) {
        return GetRegisteredPyObjPtr(name);
    } else {
        PyObject* obj = GetRegisteredPyItem<PyObject*>(name);
        if (obj == nullptr) {
            throw std::runtime_error("No registered python object named " + name + ".");
        }
        return TransPyObj2Cpp<T>(obj);
    }
}

/* 内部函数，因被模板函数使用故放在头文件中，外部请勿用 */
void GenPyFuncArgsAux(PyObject* output, Py_ssize_t pos);
template<typename T, typename... Args>
void GenPyFuncArgsAux(PyObject* output, Py_ssize_t pos, T&& next, Args&&... args)
{
    PyTuple_SetItem(output, pos, TransCppObj2Py(next));
    return GenPyFuncArgsAux(output, pos + 1, std::forward<Args>(args)...);
}

template<typename... Args>
PyObject* GenPyFuncArgs(Args&&... args)
{
    if constexpr (sizeof...(args) == 0) {
        return nullptr;
    }

    PyObject* pyArgs = PyTuple_New(sizeof...(args));
    if (pyArgs == nullptr) {
        throw std::runtime_error("No memory.");;
    }

    GenPyFuncArgsAux(pyArgs, 0, std::forward<Args>(args)...);
    return pyArgs;
}

/* 调用callable对象，参数和返回值类型支持范围同支持转换的cpp类型 */
template<typename T, typename... Args>
T CallRegisteredPyFunction(const std::string& name, Args&&... args)
{
    PyObject* callable = GetRegisteredPyItem<PyObject*>(name);
    if (callable == nullptr || !PyCallable_Check(callable)) {
        throw std::runtime_error("No registered callable python object named " + name + ".");
    }

    PyObject* pyArgs = GenPyFuncArgs(std::forward<Args>(args)...);
    PyObject* pyRet = PyObject_CallObject(callable, pyArgs);
    Py_XDECREF(pyArgs);
    if (pyRet == nullptr) {
        throw std::runtime_error("Failed to call " + name + ".");
    }

    T ret = TransPyObj2Cpp<T>(pyRet);
    Py_XDECREF(pyRet);
    return ret;
}

}
}
