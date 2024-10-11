#include <Python.h>

#include "PrecisionDebuggerIfPython.hpp"
#include "DebuggerCfgIfPython.hpp"
#include "CPythonAgent.hpp"

namespace MindStudioDebugger {

PyDoc_STRVAR(MsProbeCModuleDoc,
"The part of the module msprobe that is implemented in CXX.\n\
class _PrecisionDebugger: PrecisionDebugger in CXX \n\
class _DebuggerConfig: Configuration data of PrecisionDebugger \n\
class CPythonAgent: Used for front-end and back-end code interactions \n\
 \n\
...");

static struct PyModuleDef g_MsProbeCModule = {
    PyModuleDef_HEAD_INIT,
    "msprobe_c",                  /* m_name */
    MsProbeCModuleDoc,            /* m_doc */
    -1,                           /* m_size */
    nullptr,                      /* m_methods */
};

}

PyMODINIT_FUNC PyInit_msprobe_c(void)
{
    PyObject* m = PyModule_Create(&MindStudioDebugger::g_MsProbeCModule);
    if (m == nullptr) {
        return nullptr;
    }

    PyTypeObject* precisionDebugger = MindStudioDebugger::GetPyPrecisionDebuggerType();
    if (precisionDebugger == nullptr) {
        PyErr_SetString(PyExc_ImportError, "Failed to create class _PrecisionDebugger.");
        Py_DECREF(m);
        return nullptr;
    }
    if (PyModule_AddObject(m, "_PrecisionDebugger", reinterpret_cast<PyObject*>(precisionDebugger)) < 0) {
        PyErr_SetString(PyExc_ImportError, "Failed to bind class _PrecisionDebugger.");
        Py_DECREF(m);
        return nullptr;
    }
    Py_INCREF(precisionDebugger);

    PyTypeObject* debuggerConfig = MindStudioDebugger::GetPyDebuggerConfigType();
    if (debuggerConfig == nullptr) {
        PyErr_SetString(PyExc_ImportError, "Failed to create class _DebuggerConfig.");
        Py_DECREF(m);
        return nullptr;
    }
    if (PyModule_AddObject(m, "_DebuggerConfig", reinterpret_cast<PyObject*>(debuggerConfig)) < 0) {
        PyErr_SetString(PyExc_ImportError, "Failed to bind class _DebuggerConfig.");
        Py_DECREF(m);
        return nullptr;
    }
    Py_INCREF(debuggerConfig);

    PyObject* cpyAgent = MindStudioDebugger::GetCPythonAgentModule();
    if (cpyAgent == nullptr) {
        PyErr_SetString(PyExc_ImportError, "Failed to create submodule CPythonAgent.");
        Py_DECREF(m);
        return nullptr;
    }
    if (PyModule_AddObject(m, "CPythonAgent", cpyAgent) < 0) {
        PyErr_SetString(PyExc_ImportError, "Failed to bind submodule CPythonAgent.");
        Py_DECREF(m);
        return nullptr;
    }
    Py_INCREF(cpyAgent);

    return m;
}