#include <cstring>
#include <string>
#include <map>

#include "CPythonUtils.hpp"

namespace MindStudioDebugger {
namespace  CPythonUtils {

PyObject* CustomGetAttr(const char* type, const std::map<const char*, CustomGetAttrFuncType>& getattrfuncMap,
                        PyObject* self, PyObject* name)
{
    PyObject* ret = nullptr;
    if (!PyUnicode_Check(name)) {
        PyErr_SetString(PyExc_TypeError, "Attribution should be a string.");
        Py_RETURN_NONE;
    }

    const char* attr = PyUnicode_AsUTF8(name);
    if (attr == nullptr) {
        PyErr_SetString(PyExc_RuntimeError, "Failed to parse input.");
        Py_RETURN_NONE;
    }

    for (auto& it : getattrfuncMap) {
        if (std::strcmp(it.first, attr) == 0) {
            ret = it.second(self);
            break;
        }
    }

    if (ret == nullptr) {
        ret =  PyObject_GenericGetAttr(self, name);
    }

    if (ret == nullptr) {
        PyErr_Format(PyExc_AttributeError, "\'%s\' object has no attribute \'%s\'", type, attr);
        Py_RETURN_NONE;
    }

    return ret;
}

static std::map<std::string, PyObject*> PyObjMap = {};

int32_t RegisterPythonObject(const std::string& name, PyObject* obj)
{
    if (PyObjMap.find(name) != PyObjMap.end() || obj == nullptr) {
        return -1;
    }

    Py_INCREF(obj);
    PyObjMap[name] = obj;
    return 0;
}

void UnRegisterPythonObject(const std::string& name)
{
    auto it = PyObjMap.find(name);
    if (it == PyObjMap.end()) {
        return;
    }

    Py_XDECREF(it->second);
    PyObjMap.erase(it);
}

bool IsPyObjRegistered(const std::string& name)
{
    return PyObjMap.find(name) != PyObjMap.end();
}

PyObject* GetRegisteredPyObjPtr(const std::string& name)
{
    auto it = PyObjMap.find(name);
    if (it == PyObjMap.end()) {
        return nullptr;
    }
    return it->second;
}

template<>
std::string TransPyObj2Cpp<std::string>(PyObject* input)
{
    if (input == nullptr) {
        return std::string();
    }

    PyObject* strObj = PyObject_Str(input);
    std::string ret(PyUnicode_AsUTF8(strObj));
    Py_XDECREF(strObj);
    return ret;
}

template<>
int32_t TransPyObj2Cpp<int32_t>(PyObject* input)
{
    if (input == nullptr) {
        return 0;
    }

    if (!PyLong_Check(input)) {
        throw std::runtime_error("The object is not an integer.");
    }

    return static_cast<int32_t>(PyLong_AsLong(input));
}

template<>
uint32_t TransPyObj2Cpp<uint32_t>(PyObject* input)
{
    if (input == nullptr) {
        return 0;
    }

    if (!PyLong_Check(input)) {
        throw std::runtime_error("The object is not an integer.");
    }

    return static_cast<uint32_t>(PyLong_AsUnsignedLong(input));
}

template<>
double TransPyObj2Cpp<double>(PyObject* input)
{
    if (input == nullptr) {
        return 0.0;
    }

    if (!PyFloat_Check(input)) {
        throw std::runtime_error("The object is not an float.");
    }

    return PyFloat_AsDouble(input);
}

template<>
bool TransPyObj2Cpp<bool>(PyObject* input)
{
    if (input == nullptr) {
        return false;
    }

    return PyObject_IsTrue(input);
}

template<typename T>
std::vector<T> TransPyIterable2Cpp(PyObject* iterable)
{
    PyObject* item = nullptr;
    PyObject* iter = PyObject_GetIter(iterable);
    if (iter == NULL) {
        throw std::runtime_error("The object is not iterable.");
    }

    std::vector<T> ret;
    while ((item = PyIter_Next(iter)) != NULL) {
        ret.push_back(TransPyObj2Cpp<T>(item));
        Py_DECREF(item);
    }

    if (PyErr_Occurred()) {
        PyErr_Print();
    }
    Py_DECREF(iter);

    return ret;
}

template<>
std::vector<std::string> TransPyObj2Cpp<std::vector<std::string>>(PyObject* input)
{
    return TransPyIterable2Cpp<std::string>(input);
}
template<>
std::vector<int32_t> TransPyObj2Cpp<std::vector<int32_t>>(PyObject* input)
{
    return TransPyIterable2Cpp<int32_t>(input);
}
template<>
std::vector<uint32_t> TransPyObj2Cpp<std::vector<uint32_t>>(PyObject* input)
{
    return TransPyIterable2Cpp<uint32_t>(input);
}
template<>
std::vector<double> TransPyObj2Cpp<std::vector<double>>(PyObject* input)
{
    return TransPyIterable2Cpp<double>(input);
}
template<>
std::vector<bool> TransPyObj2Cpp<std::vector<bool>>(PyObject* input)
{
    return TransPyIterable2Cpp<bool>(input);
}

void GenPyFuncArgsAux(PyObject* output, Py_ssize_t pos)
{
    return;
}

}
}