#include <cstring>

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

}
}