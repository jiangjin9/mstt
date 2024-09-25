#include <string>
#include <map>
#include <Python.h>

#include "utils/CPythonUtils.hpp"
#include "base/DebuggerConfigFieldMap.hpp"

namespace MindStudioDebugger {

static PyMethodDef DebuggerConfigNoMethods[] = {
    {nullptr, nullptr, 0, nullptr}
};

#define GET_TASK_CONFIG_AND_CHECK(task, cfg) \
    std::shared_ptr<const task##Cfg> cfg = DebuggerConfig::GetInstance().Get##task##Cfg(); \
    if (cfg == nullptr) {                                                                  \
        PyErr_SetString(PyExc_RuntimeError, "The task "#task" is not configured.");        \
        Py_RETURN_NONE;                                                                    \
    }

#define DEFINE_TASK_PY_TYPE(taskname)                                                \
    PyTypeObject Py##taskname##ConfigType = {                                        \
        PyVarObject_HEAD_INIT(&PyType_Type, 0)                                       \
        "msprobe_c._"#taskname"Config",             /* tp_name */                    \
        0,                                          /* tp_basicsize */               \
        0,                                          /* tp_itemsize */                \
        /* methods */                                                                \
        0,                                          /* tp_dealloc */                 \
        0,                                          /* tp_vectorcall_offset */       \
        0,                                          /* tp_getattr */                 \
        0,                                          /* tp_setattr */                 \
        0,                                          /* tp_as_async */                \
        0,                                          /* tp_repr */                    \
        0,                                          /* tp_as_number */               \
        0,                                          /* tp_as_sequence */             \
        0,                                          /* tp_as_mapping */              \
        0,                                          /* tp_hash */                    \
        0,                                          /* tp_call */                    \
        0,                                          /* tp_str */                     \
        taskname##ConfigGetAttr,                    /* tp_getattro */                \
        0,                                          /* tp_setattro */                \
        0,                                          /* tp_as_buffer */               \
        Py_TPFLAGS_DEFAULT,                         /* tp_flags */                   \
        0,                                          /* tp_doc */                     \
        0,                                          /* tp_traverse */                \
        0,                                          /* tp_clear */                   \
        0,                                          /* tp_richcompare */             \
        0,                                          /* tp_weaklistoffset */          \
        0,                                          /* tp_iter */                    \
        0,                                          /* tp_iternext */                \
        DebuggerConfigNoMethods,                    /* tp_methods */                 \
        0,                                          /* tp_members */                 \
        0,                                          /* tp_getset */                  \
        &PyBaseObject_Type,                         /* tp_base */                    \
        0,                                          /* tp_dict */                    \
        0,                                          /* tp_descr_get */               \
        0,                                          /* tp_descr_set */               \
        0,                                          /* tp_dictoffset */              \
        0,                                          /* tp_init */                    \
        0,                                          /* tp_alloc */                   \
        0,                                          /* tp_new */                     \
        PyObject_Del,                               /* tp_free */                    \
    }

static std::vector<std::string> TransDataMode2Str(const DebuggerDataDirection direction, const DebuggerDataInOut inout)
{
    std::vector<std::string> output;
    if (direction == DebuggerDataDirection::DIRECTION_BOTH && inout == DebuggerDataInOut::INOUT_BOTH) {
        output.emplace_back(kDataModeAll);
    } else {
        if (direction == DebuggerDataDirection::DIRECTION_FORWARD) {
            output.emplace_back(kDirectionForward);
        } else if (direction == DebuggerDataDirection::DIRECTION_BACKWARD) {
            output.emplace_back(kDirectionBackward);
        } else {
            output.emplace_back(kDirectionForward);
            output.emplace_back(kDirectionBackward);
        }
        if (inout == DebuggerDataInOut::INOUT_INPUT) {
            output.emplace_back(kInOutInput);
        } else if (inout == DebuggerDataInOut::INOUT_OUTPUT) {
            output.emplace_back(kInOutOutput);
        } else {
            output.emplace_back(kInOutInput);
            output.emplace_back(kInOutOutput);
        }
    }
    return output;
}


/**************************************************************************************************************/
/***********************************FreeBenchmarkConfig********************************************************/
/**************************************************************************************************************/
static PyObject* FreeBenchmarkConfigGetScope(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->scope);
}

static PyObject* FreeBenchmarkConfigGetList(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->list);
}

static PyObject* FreeBenchmarkConfigGetFuzzDevice(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    DebuggerDevType dev = cfg->fuzzDevice;
    std::string devStr = GetNameFromEnumId(DeviceTypeEnum2Name, static_cast<int32_t>(dev));
    return CPythonUtils::TransCppObj2Py(devStr);
}

static PyObject* FreeBenchmarkConfigGetPertMode(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    DebuggerPertMode pertMode = cfg->pertMode;
    std::string pertModeStr = GetNameFromEnumId(PertModeEnum2Name, static_cast<int32_t>(pertMode));
    return CPythonUtils::TransCppObj2Py(pertModeStr);
}

static PyObject* FreeBenchmarkConfigGetHandlerType(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    FreeBenchmarkHandlerType handlerType = cfg->handlerType;
    std::string typeStr = GetNameFromEnumId(FreeBenchmarkHandlerTypeEnum2Name, static_cast<int32_t>(handlerType));
    return CPythonUtils::TransCppObj2Py(typeStr);
}

static PyObject* FreeBenchmarkConfigGetFuzzLevel(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    DebuggerLevel fuzzLevel = cfg->fuzzLevel;
    std::string typeStr = GetNameFromEnumId(DebuggerLevelEnum2Name, static_cast<int32_t>(fuzzLevel));
    return CPythonUtils::TransCppObj2Py(typeStr);
}

static PyObject* FreeBenchmarkConfigGetFuzzStage(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    DebuggerDataDirection fuzzStage = cfg->fuzzStage;
    std::string fuzzStageStr = GetNameFromEnumId(DataDirectionEnum2Name, static_cast<int32_t>(fuzzStage));
    return CPythonUtils::TransCppObj2Py(fuzzStageStr);
}

static PyObject* FreeBenchmarkConfigGetIfPreheat(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->ifPreheat);
}

static PyObject* FreeBenchmarkConfigGetPreheatStep(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->preheatStep);
}

static PyObject* FreeBenchmarkConfigGetMaxSaple(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(FreeBenchmark, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->maxSaple);
}

static const std::map<const char*, CPythonUtils::CustomGetAttrFuncType> freeBenchmarkConfigAttrfuncMap = {
    {"scope", FreeBenchmarkConfigGetScope},
    {"list", FreeBenchmarkConfigGetList},
    {"fuzz_device", FreeBenchmarkConfigGetFuzzDevice},
    {"pert_mode", FreeBenchmarkConfigGetPertMode},
    {"handler_type", FreeBenchmarkConfigGetHandlerType},
    {"fuzz_level", FreeBenchmarkConfigGetFuzzLevel},
    {"fuzz_stage", FreeBenchmarkConfigGetFuzzStage},
    {"if_preheat", FreeBenchmarkConfigGetIfPreheat},
    {"preheat_step", FreeBenchmarkConfigGetPreheatStep},
    {"max_sample", FreeBenchmarkConfigGetMaxSaple},
};

static PyObject* FreeBenchmarkConfigGetAttr(PyObject* self, PyObject* name)
{
    return CPythonUtils::CustomGetAttr("FreeBenchmarkConfig", freeBenchmarkConfigAttrfuncMap, self, name);
}

DEFINE_TASK_PY_TYPE(FreeBenchmark);

/**************************************************************************************************************/
/*************************************StatisticsConfig*********************************************************/
/**************************************************************************************************************/
static PyObject* StatisticsConfigGetScope(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(Statistics, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->scope);
}

static PyObject* StatisticsConfigGetList(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(Statistics, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->list);
}

static PyObject* StatisticsConfigGetDataMode(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(Statistics, cfg);
    std::vector<std::string> output = TransDataMode2Str(cfg->direction, cfg->inout);
    return CPythonUtils::TransCppObj2Py(output);
}

static PyObject* StatisticsConfigGetSummaryMode(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(Statistics, cfg);
    std::vector<std::string> modeNames;

    for (auto& opt : cfg->summaryOption) {
        std::string modeName = GetNameFromEnumId(SummaryOptionEnum2Name, static_cast<int32_t>(opt));
        modeNames.emplace_back(modeName);
        break;
    }

    return CPythonUtils::TransCppObj2Py(modeNames);
}

static const std::map<const char*, CPythonUtils::CustomGetAttrFuncType> statisticsConfigAttrfuncMap = {
    {"scope", StatisticsConfigGetScope},
    {"list", StatisticsConfigGetList},
    {"data_mode", StatisticsConfigGetDataMode},
    {"summary_mode", StatisticsConfigGetSummaryMode},
};

static PyObject* StatisticsConfigGetAttr(PyObject* self, PyObject* name)
{
    return CPythonUtils::CustomGetAttr("StatisticsConfig", statisticsConfigAttrfuncMap, self, name);
}

DEFINE_TASK_PY_TYPE(Statistics);

/**************************************************************************************************************/
/*************************************DumpTensorConfig*********************************************************/
/**************************************************************************************************************/
static PyObject* DumpTensorConfigGetScope(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(DumpTensor, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->scope);
}

static PyObject* DumpTensorConfigGetList(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(DumpTensor, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->list);
}

static PyObject* DumpTensorConfigGetDataMode(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(DumpTensor, cfg);
    std::vector<std::string> output = TransDataMode2Str(cfg->direction, cfg->inout);
    return CPythonUtils::TransCppObj2Py(output);
}

static PyObject* DumpTensorConfigGetFileFormat(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(DumpTensor, cfg);
    DebuggerDumpFileFormat format = cfg->fileFormat;
    std::string formatStr = GetNameFromEnumId(DumpFileFormatEnum2Name, static_cast<int32_t>(format));
    return CPythonUtils::TransCppObj2Py(formatStr);
}

static PyObject* DumpTensorConfigGetBackwardInput(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(DumpTensor, cfg);
    const std::vector<std::string>& output = cfg->backwardInput;
    return CPythonUtils::TransCppObj2Py(output);
}

static const std::map<const char*, CPythonUtils::CustomGetAttrFuncType> dumpTensorConfigAttrfuncMap = {
    {"scope", DumpTensorConfigGetScope},
    {"list", DumpTensorConfigGetList},
    {"data_mode", DumpTensorConfigGetDataMode},
    {"file_format", DumpTensorConfigGetFileFormat},
    {"backward_input", DumpTensorConfigGetBackwardInput},
};

static PyObject* DumpTensorConfigGetAttr(PyObject* self, PyObject* name)
{
    return CPythonUtils::CustomGetAttr("DumpTensorConfig", dumpTensorConfigAttrfuncMap, self, name);
}

DEFINE_TASK_PY_TYPE(DumpTensor);

/**************************************************************************************************************/
/*************************************OverflowCheckConfig******************************************************/
/**************************************************************************************************************/
static PyObject* OverflowCheckConfigGetOverflowNums(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(OverflowCheck, cfg);
    return CPythonUtils::TransCppObj2Py(cfg->overflowNums);
}

static PyObject* OverflowCheckConfigGetCheckMode(PyObject* self)
{
    GET_TASK_CONFIG_AND_CHECK(OverflowCheck, cfg);
    DebuggerOpCheckLevel mode = cfg->checkMode;
    std::string modeStr = GetNameFromEnumId(OpCheckLevelEnum2Name, static_cast<int32_t>(mode));
    return CPythonUtils::TransCppObj2Py(modeStr);
}

static const std::map<const char*, CPythonUtils::CustomGetAttrFuncType> overflowCheckConfigAttrfuncMap = {
    {"overflow_nums", OverflowCheckConfigGetOverflowNums},
    {"check_mode", OverflowCheckConfigGetCheckMode},
};

static PyObject* OverflowCheckConfigGetAttr(PyObject* self, PyObject* name)
{
    return CPythonUtils::CustomGetAttr("OverflowCheckConfig", overflowCheckConfigAttrfuncMap, self, name);
}

DEFINE_TASK_PY_TYPE(OverflowCheck);

/**************************************************************************************************************/
/**********************************DebuggerConfig(Common&Total)************************************************/
/**************************************************************************************************************/
typedef struct {
    PyObject_HEAD
    PyObject* freeBenchmarkCfg;
    PyObject* statisticsCfg;
    PyObject* dumpTensorCfg;
    PyObject* overflowCheckCfg;
} PyDebuggerConfigObj;

static PyObject* NewDebuggerConfig(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    if (type == nullptr || type->tp_alloc == nullptr) {
        throw std::runtime_error("DebuggerConfig: type or alloc is nullptr.");
    }

    /* 单例,减少重复构造 */
    static PyObject* self = nullptr;
    if (self != nullptr) {
        return self;
    }

    if (self == nullptr) {
        self =  type->tp_alloc(type, 0);
    }

    if (self == nullptr) {
        return nullptr;
    }

    PyDebuggerConfigObj* cfg = reinterpret_cast<PyDebuggerConfigObj*>(self);
    cfg->freeBenchmarkCfg = nullptr;
    cfg->statisticsCfg = nullptr;
    cfg->dumpTensorCfg = nullptr;
    cfg->overflowCheckCfg = nullptr;

    return self;
}

static int InitDebuggerConfig(PyObject *self, PyObject *args, PyObject *kws)
{
    DebuggerConfig& cfg = DebuggerConfig::GetInstance();
    if (!cfg.IsCfgLoaded()) {
        PyErr_SetString(PyExc_RuntimeError, "Please create an instance of PrecisionDebugger first.");
        return -1;
    }

    PyDebuggerConfigObj* obj = reinterpret_cast<PyDebuggerConfigObj*>(self);
    if (cfg.GetFreeBenchmarkCfg() != nullptr) {
        obj->freeBenchmarkCfg = PyObject_New(PyObject, &PyFreeBenchmarkConfigType);
    }
    if (cfg.GetStatisticsCfg() != nullptr) {
        obj->statisticsCfg = PyObject_New(PyObject, &PyStatisticsConfigType);
    }
    if (cfg.GetDumpTensorCfg() != nullptr) {
        obj->dumpTensorCfg = PyObject_New(PyObject, &PyDumpTensorConfigType);
    }
    if (cfg.GetOverflowCheckCfg() != nullptr) {
        obj->overflowCheckCfg = PyObject_New(PyObject, &PyOverflowCheckConfigType);
    }

    return 0;
}

static PyObject* DebuggerConfigGetFramework(PyObject* self)
{
    DebuggerFramework fwk = DebuggerConfig::GetInstance().GetFramework();
    std::string fwkStr = GetNameFromEnumId(FrameworkEnum2Name, static_cast<int32_t>(fwk));
    return CPythonUtils::TransCppObj2Py(fwkStr);
}

/* 兼容老版本只支持一个task的用户习惯 */
static PyObject* DebuggerConfigGetTask(PyObject* self)
{
    const std::vector<DebuggerTaskType>& tasks = DebuggerConfig::GetInstance().GetTaskList();
    if (tasks.size() != 1) {
        PyErr_Format(PyExc_RuntimeError, "There %u tasks configured, expect 1", tasks.size());
        Py_RETURN_NONE;
    }

    std::string taskName = GetNameFromEnumId(TaskTypeEnum2Name, static_cast<int32_t>(tasks.front()));
    return CPythonUtils::TransCppObj2Py(taskName);
}

static PyObject* DebuggerConfigGetTasks(PyObject* self)
{
    const std::vector<DebuggerTaskType>& tasks = DebuggerConfig::GetInstance().GetTaskList();
    std::vector<std::string> taskNames;

    for (auto& task : tasks) {
        std::string taskName = GetNameFromEnumId(TaskTypeEnum2Name, static_cast<int32_t>(task));
        taskNames.emplace_back(taskName);
        break;
    }

    return CPythonUtils::TransCppObj2Py(taskNames);
}

static PyObject* DebuggerConfigGetOutputPath(PyObject* self)
{
    return CPythonUtils::TransCppObj2Py(DebuggerConfig::GetInstance().GetOutputPath());
}

static PyObject* DebuggerConfigGetRank(PyObject* self)
{
    const std::vector<uint32_t>& rank = DebuggerConfig::GetInstance().GetRankRange();
    return CPythonUtils::TransCppObj2Py(rank);
}

static PyObject* DebuggerConfigGetStep(PyObject* self)
{
    const std::vector<uint32_t>& steps = DebuggerConfig::GetInstance().GetStepRange();
    return CPythonUtils::TransCppObj2Py(steps);
}

static PyObject* DebuggerConfigGetDebugLevel(PyObject* self)
{
    DebuggerLevel level = DebuggerConfig::GetInstance().GetDebugLevel();
    std::string levelStr = GetNameFromEnumId(DebuggerLevelEnum2Name, static_cast<int32_t>(level));
    return CPythonUtils::TransCppObj2Py(levelStr);
}

static PyObject* DebuggerConfigGetSeed(PyObject* self)
{
    return CPythonUtils::TransCppObj2Py(DebuggerConfig::GetInstance().GetRandSeed());
}

static PyObject* DebuggerConfigIsDeterministic(PyObject* self)
{
    return CPythonUtils::TransCppObj2Py(DebuggerConfig::GetInstance().IsDeterministic());
}

static PyObject* DebuggerConfigIsDataLoadEnable(PyObject* self)
{
    return CPythonUtils::TransCppObj2Py(DebuggerConfig::GetInstance().IsDataloaderEnable());
}

static PyObject* DebuggerConfigGetFreeBenchmarkCfg(PyObject* self)
{
    PyObject* ret = reinterpret_cast<PyDebuggerConfigObj*>(self)->freeBenchmarkCfg;
    if (ret == nullptr) {
        Py_RETURN_NONE;
    }
    Py_INCREF(ret);
    return ret;
}

static PyObject* DebuggerConfigGetStatisticsCfg(PyObject* self)
{
    PyObject* ret = reinterpret_cast<PyDebuggerConfigObj*>(self)->statisticsCfg;
    if (ret == nullptr) {
        Py_RETURN_NONE;
    }

    Py_INCREF(ret);
    return ret;
}

static PyObject* DebuggerConfigGetDumpTensorCfg(PyObject* self)
{
    PyObject* ret = reinterpret_cast<PyDebuggerConfigObj*>(self)->dumpTensorCfg;
    if (ret == nullptr) {
        Py_RETURN_NONE;
    }

    Py_INCREF(ret);
    return ret;
}

static PyObject* DebuggerConfigGetOverflowCheckCfg(PyObject* self)
{
    PyObject* ret = reinterpret_cast<PyDebuggerConfigObj*>(self)->overflowCheckCfg;
    if (ret == nullptr) {
        Py_RETURN_NONE;
    }

    Py_INCREF(ret);
    return ret;
}

static const std::map<const char*, CPythonUtils::CustomGetAttrFuncType> commonConfigAttrfuncMap = {
    {"framework", DebuggerConfigGetFramework},
    {"task", DebuggerConfigGetTask},
    {"tasks", DebuggerConfigGetTasks},
    {"dump_path", DebuggerConfigGetOutputPath},
    {"rank", DebuggerConfigGetRank},
    {"step", DebuggerConfigGetStep},
    {"levle", DebuggerConfigGetDebugLevel},
    {"seed", DebuggerConfigGetSeed},
    {"is_deterministic", DebuggerConfigIsDeterministic},
    {"enable_dataloader", DebuggerConfigIsDataLoadEnable},
    {"free_benchmark_config", DebuggerConfigGetFreeBenchmarkCfg},
    {"statistics_config", DebuggerConfigGetStatisticsCfg},
    {"tensor_config", DebuggerConfigGetDumpTensorCfg},
    {"overflow_check_config", DebuggerConfigGetOverflowCheckCfg},
};

static PyObject* CommonConfigGetAttr(PyObject* self, PyObject* name)
{
    return CPythonUtils::CustomGetAttr("DebuggerConfig", commonConfigAttrfuncMap, self, name);
}

static PyMethodDef DebuggerConfigMethods[] = {
    {nullptr, nullptr, 0, nullptr}
};

PyTypeObject PyDebuggerConfigType = {
    PyVarObject_HEAD_INIT(&PyType_Type, 0)
    "msprobe_c._DebuggerConfig",                /* tp_name */
    sizeof(PyDebuggerConfigObj),                /* tp_basicsize */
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
    CommonConfigGetAttr,                        /* tp_getattro */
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
    DebuggerConfigMethods,                      /* tp_methods */
    0,                                          /* tp_members */
    0,                                          /* tp_getset */
    &PyBaseObject_Type,                         /* tp_base */
    0,                                          /* tp_dict */
    0,                                          /* tp_descr_get */
    0,                                          /* tp_descr_set */
    0,                                          /* tp_dictoffset */
    InitDebuggerConfig,                         /* tp_init */
    0,                                          /* tp_alloc */
    NewDebuggerConfig,                          /* tp_new */
    PyObject_Del,                               /* tp_free */
};

PyTypeObject* GetPyDebuggerConfigType()
{
    static bool init = false;
    if (!init) {
        if (PyType_Ready(&PyFreeBenchmarkConfigType) < 0) {
            return nullptr;
        }
        if (PyType_Ready(&PyStatisticsConfigType) < 0) {
            return nullptr;
        }
        if (PyType_Ready(&PyDumpTensorConfigType) < 0) {
            return nullptr;
        }
        if (PyType_Ready(&PyOverflowCheckConfigType) < 0) {
            return nullptr;
        }
        if (PyType_Ready(&PyDebuggerConfigType) < 0) {
            return nullptr;
        } 
        init = true;
    }
    return &PyDebuggerConfigType;
}

}
