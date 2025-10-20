#!/bin/bash
CUR_DIR=$(dirname $(readlink -f $0))
TOP_DIR=${CUR_DIR}/..
TEST_DIR=${TOP_DIR}/"test"
SRC_DIR=${TOP_DIR}/../

install_pytest() {
    if ! pip show pytest &> /dev/null; then
        echo "pytest not found, trying to install..."
        pip install pytest
    fi

    if ! pip show pytest-cov &> /dev/null; then
        echo "pytest-cov not found, trying to install..."
        pip install pytest-cov
    fi
}

acc_check() {
    install_pytest

    export PYTHONPATH=${SRC_DIR}:${PYTHONPATH}
    python3 acc_check.py
}

main() {
    cd ${TEST_DIR} && acc_check
}

main $@
