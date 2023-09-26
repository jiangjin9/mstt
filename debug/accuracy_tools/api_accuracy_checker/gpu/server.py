# !/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2023. All rights reserved.

import tempfile

import uvicorn
from fastapi import Form, FastAPI, UploadFile, File
from fastapi.responses import PlainTextResponse

from api_accuracy_checker.gpu.service import load_and_run_api, accept_store_temp
from api_accuracy_checker.common.utils import print_info_log, print_error_log

app = FastAPI()


@app.post("/run-api")
def run_api_by_file(api_name: str = Form(description="api name"), up_input_file: UploadFile = File(),
                    gpu_id: int = Form(default=0, description="gpu id")):
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            _input_file = accept_store_temp(temp_dir, [up_input_file])[0]
            print_info_log(f"Test {api_name}: input: {_input_file}")
            res = load_and_run_api(_input_file, f"cuda:{gpu_id}")
        except Exception as e:
            print_error_log("Http 500 Internal Server Error.")
        return PlainTextResponse(content=res)


@app.get("/hello")
def hello_world():
    return {"result": "hello"}


if __name__ == '__main__':
    uvicorn.run(app, host="0.0.0.0", port=8000)
