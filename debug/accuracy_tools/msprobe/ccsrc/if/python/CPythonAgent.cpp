#include <stdexcept>
#include <exception>
#include <cstring>

#include <Python.h>

#include "utils/CPythonUtils.hpp"

namespace MindStudioDebugger {

PyDoc_STRVAR(CPythonAgentModuleDoc,
"A module for Python code to interact with C++ code.\n\
 \n\
...");

static PyObject* CPythonAgentRegister(PyObject *module, PyObject *args)
{
    if (args == nullptr || PyTuple_GET_SIZE(args) != 2) {
        PyErr_SetString(PyExc_TypeError, "\'register_context\' expects 2 arguments.");
        Py_RETURN_NONE;
    }

    PyObject* obj = nullptr;
    const char* name = nullptr;
    if (!PyArg_ParseTuple(args, "sO", &name, &obj)) {
        PyErr_SetString(PyExc_TypeError, "\"name\" should be a string and \"obj\" should be a python object.");
        Py_RETURN_NONE;
    }

    if (CPythonUtils::RegisterPythonObject(name, obj) != 0) {
        if (CPythonUtils::IsPyObjRegistered(name)) {
            PyErr_Format(PyExc_RuntimeError, "\"%s\" has been registered already.", name);
        } else {
            PyErr_Format(PyExc_RuntimeError, "Failed to register \"%s\".", name);
        }
    }

    Py_RETURN_NONE;
}

static PyObject* CPythonAgentUnRegister(PyObject *module, PyObject *obj)
{
    if(obj == nullptr || !PyUnicode_Check(obj)) {
        PyErr_SetString(PyExc_TypeError, "\"name\" should be a string.");
        Py_RETURN_NONE;
    }

    CPythonUtils::UnRegisterPythonObject(CPythonUtils::TransPyObj2Cpp<std::string>(obj));
    Py_RETURN_NONE;
}

static PyObject* CPythonAgentGetContext(PyObject *module, PyObject *obj)
{
    if(obj == nullptr || !PyUnicode_Check(obj)) {
        PyErr_SetString(PyExc_TypeError, "\"name\" should be a string.");
        Py_RETURN_NONE;
    }

    std::string name = CPythonUtils::TransPyObj2Cpp<std::string>(obj);
    if (!CPythonUtils::IsPyObjRegistered(name)) {
        Py_RETURN_NONE;
    }

    return CPythonUtils::GetRegisteredPyItem<PyObject*>(name);
}

PyDoc_STRVAR(RegisterDoc,
"register_context(name, obj)\n--\n\nRegister a python object, which will be available on the backend.");
PyDoc_STRVAR(UnregisterDoc,
"unregister_context(name)\n--\n\nUnregister a python object.");
PyDoc_STRVAR(GetDoc,
"get_context(name)\n--\n\nGet a python object, which may be register by the backend.");

static PyMethodDef CPythonAgentMethods[] = {
    {"register_context", reinterpret_cast<PyCFunction>(CPythonAgentRegister), METH_VARARGS, RegisterDoc},
    {"unregister_context", reinterpret_cast<PyCFunction>(CPythonAgentUnRegister), METH_O, UnregisterDoc},
    {"get_context", reinterpret_cast<PyCFunction>(CPythonAgentGetContext), METH_O, GetDoc},
    {nullptr, nullptr, 0, nullptr}
};

static struct PyModuleDef g_CPythonAgentModule = {
    PyModuleDef_HEAD_INIT,
    "msprobe_c.CPythonAgent",     /* m_name */
    CPythonAgentModuleDoc,        /* m_doc */
    -1,                           /* m_size */
    CPythonAgentMethods,          /* m_methods */
};

PyObject* GetCPythonAgentModule()
{
    return PyModule_Create(&g_CPythonAgentModule);
}

}