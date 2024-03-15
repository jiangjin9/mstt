#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from cleo.application import Application

from cc_debugger.auto_plugging.instrument import CCDCommand


def main():
    application = Application()
    application.add(CCDCommand())
    application.run()


if __name__ == "__main__":
    main()
