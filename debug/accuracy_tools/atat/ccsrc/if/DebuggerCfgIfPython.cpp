

#include <Python.h>

#include "base/DebuggerConfigFieldMap.hpp"

namespace MindStudioDebugger {

static PyObject* GetConfigOption(PyObject *self, PyObject *key)
{

}


PyDoc_STRVAR(getitemDoc,
"__getitem__($self, key, /)\n--\n\nReturn self[key].");

static PyMethodDef debuggerConfigMethods[] = {
    {"__getitem__", GetConfigOption, METH_O | METH_COEXIST, getitemDoc},
    {nullptr, nullptr, 0, nullptr}
};

PyTypeObject PyDebuggerConfigType = {
    PyVarObject_HEAD_INIT(&PyType_Type, 0)
    "DebuggerConfig",                           /* tp_name */
    0,                                          /* tp_basicsize */
    0,                                          /* tp_itemsize */
    /* methods */
    0,                                          /* tp_dealloc */
    0,                                          /* tp_vectorcall_offset */
    0,                                          /* tp_getattr */
    0,                                          /* tp_setattr */
    0,                                          /* tp_as_async */
    0,                                          /* tp_repr */
    0,                                          /* tp_as_number */
    0,                                          /* tp_as_sequence */
    0,                                          /* tp_as_mapping */
    0,                                          /* tp_hash */
    0,                                          /* tp_call */
    0,                                          /* tp_str */
    0,                                          /* tp_getattro */
    0,                                          /* tp_setattro */
    0,                                          /* tp_as_buffer */
    Py_TPFLAGS_DEFAULT,                         /* tp_flags */
    0,                                          /* tp_doc */
    0,                                          /* tp_traverse */
    0,                                          /* tp_clear */
    0,                                          /* tp_richcompare */
    0,                                          /* tp_weaklistoffset */
    0,                                          /* tp_iter */
    0,                                          /* tp_iternext */
    debuggerConfigMethods,                      /* tp_methods */
    0,                                          /* tp_members */
    0,                                          /* tp_getset */
    &PyBaseObject_Type,                         /* tp_base */
    0,                                          /* tp_dict */
    0,                                          /* tp_descr_get */
    0,                                          /* tp_descr_set */
    0,                                          /* tp_dictoffset */
    0,                                          /* tp_init */
    0,                                          /* tp_alloc */
    PyBaseObject_Type.tp_new,                   /* tp_new */
    PyObject_Del,                               /* tp_free */
};

}



