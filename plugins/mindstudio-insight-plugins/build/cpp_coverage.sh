#!/bin/bash
 # Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 # UT执行失败时退出
set -e
set -x
CUR_DIR=$(dirname $(readlink -f $0))
Build_DIR=${CUR_DIR}
python build.py --release --test
OUTPUT_DIR=${Build_DIR}/scalar/output/cpp_coverage/Linux/x86_64
cd ${OUTPUT_DIR}
./Scalar_test
cd ${OUTPUT_DIR}
test_dir=$(find ${Build_DIR} -name 'Scalar_test.dir')
echo "Test coverage data dir:${test_dir}"
echo "************************ Generate Scalar Coverage Start ****************************************"
LCOV_RC="--no-checksum --rc lcov_branch_coverage=1 --rc geninfo_no_exception_branch=1 --rc geninfo_unexecuted_blocks=1 --ignore-errors mismatch"
REPORT_DIR=${Build_DIR}/coverage_report
if [ ! -d "${REPORT_DIR}" ] ; then
  mkdir -p ${REPORT_DIR}
fi
lcov -c -d ${test_dir} -o ${REPORT_DIR}/lcov_scalar_test.info ${LCOV_RC}
lcov -r ${REPORT_DIR}/lcov_scalar_test.info "*include*" -o ${REPORT_DIR}/lcov_scalar_test.info ${LCOV_RC}
lcov -r ${REPORT_DIR}/lcov_scalar_test.info "*proto*" -o ${REPORT_DIR}/lcov_scalar_test.info ${LCOV_RC}
lcov -r ${REPORT_DIR}/lcov_scalar_test.info "*plugin_core*" -o ${REPORT_DIR}/lcov_scalar_test.info ${LCOV_RC}
lcov -r ${REPORT_DIR}/lcov_scalar_test.info "*Handler*" -o ${REPORT_DIR}/lcov_scalar_test.info ${LCOV_RC}
lcov -r ${REPORT_DIR}/lcov_scalar_test.info "*test*" -o ${REPORT_DIR}/lcov_scalar_test.info ${LCOV_RC}

echo "********************* Generate Scalar Coverage Stop **********************************************"

genhtml ${REPORT_DIR}/lcov_scalar_test.info -o ${REPORT_DIR}/result --branch-coverage
echo "Report:${REPORT_DIR}"



