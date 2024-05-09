from unittest import TestCase
import pytest
import torch
from calibrator.functional.step_post_process import build_step_post_process
from calibrator.common.exceptions import StepException


class Config():
    def __init__(self, on_step_end):
        self.on_step_end = on_step_end


class TestNoStep(TestCase):
    def testNoStep(self):
        config = Config(None)
        self.assertIsNone(build_step_post_process(config))

    def testMisc(self):
        config = Config('na')
        self.assertRaises(StepException, build_step_post_process, config)