import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from msprobe.core.dump.tf_model import (
    FrozenGraphActuator,
    FrozenGraphActuatorCPU,
    FrozenGraphActuatorNPU,
)
from msprobe.utils.exceptions import MsprobeException


class TestFrozenGraphActuator(unittest.TestCase):

    @patch("msprobe.core.dump.tf_model.dependent.get_tensorflow")
    def setUp(self, mock_get_tf):
        mock_tf = MagicMock()
        mock_rewriter_config = MagicMock()
        mock_get_tf.return_value = (mock_tf, mock_rewriter_config, None)
        self.actuator = FrozenGraphActuator(
            model_path="fake_model.pb", input_shape=(1, 224, 224, 3), input_path="input.npy"
        )
        self.tf = mock_tf
        self.actuator.tf = mock_tf

    @patch("msprobe.core.dump.tf_model.dependent.get_tensorflow")
    def test_import_tf_success(self, mock_get_tf):
        mock_tf = MagicMock()
        mock_rewriter = MagicMock()
        mock_get_tf.return_value = (mock_tf, mock_rewriter, "extra")
        tf, rewriter = FrozenGraphActuator._import_tf()
        self.assertEqual(tf, mock_tf)
        self.assertEqual(rewriter, mock_rewriter)
        mock_tf.compat.v1.disable_eager_execution.assert_called_once()

    @patch("msprobe.core.dump.tf_model.dependent.get_tensorflow")
    def test_import_tf_none(self, mock_get_tf):
        mock_get_tf.return_value = (None, None, None)
        tf, rewriter = FrozenGraphActuator._import_tf()
        self.assertIsNone(tf)
        self.assertIsNone(rewriter)

    @patch("msprobe.core.dump.tf_model.load_pb_frozen_graph_model")
    def test_load_model(self, mock_load_pb):
        mock_graph_def = MagicMock()
        mock_load_pb.return_value = mock_graph_def
        self.actuator.load_model()
        mock_load_pb.assert_called_once_with("fake_model.pb")
        self.assertEqual(self.actuator.graph_def, mock_graph_def)

    def test_get_tensor_name(self):
        name = FrozenGraphActuator._get_tensor_name("input:0")
        self.assertEqual(name, "input")
        name = FrozenGraphActuator._get_tensor_name("no_colon")
        self.assertEqual(name, "no_colon")

    def test_tf_shape_to_list(self):
        mock_shape = MagicMock()
        dim1 = MagicMock(size=1)
        dim2 = MagicMock(size=-1)
        dim3 = MagicMock(size=3)
        mock_shape.dim = [dim1, dim2, dim3]
        result = FrozenGraphActuator._tf_shape_to_list(mock_shape)
        self.assertEqual(result, [1, None, 3])

    def test_get_input_tensor_info(self):
        mock_dtype = MagicMock()
        mock_dtype.type = 1
        mock_tensor_shape = MagicMock()
        mock_tensor_shape.dim = [MagicMock(size=1), MagicMock(size=224)]
        node = MagicMock()
        node.name = "input_node"
        node.op = "Placeholder"
        node.attr = {"dtype": mock_dtype, "shape": MagicMock(shape=mock_tensor_shape)}
        self.actuator.graph_def = MagicMock()
        self.actuator.graph_def.node = [node]
        self.actuator.tf.dtypes.as_dtype.return_value = "float32"
        self.actuator.process_tensor_shape = MagicMock(
            return_value=[{"name": "input_node", "shape": [1, 224], "type": "float32"}]
        )
        result = self.actuator.get_input_tensor_info()
        self.assertEqual(len(result), 1)
        self.assertIn("input_node", self.actuator.all_node_names)

    def test_close_session(self):
        mock_sess = MagicMock()
        self.actuator.sess = mock_sess
        self.actuator.close()
        mock_sess.close.assert_called_once()
        self.assertIsNone(self.actuator.sess)

    def test_close_session_no_attr(self):
        self.actuator.sess = None
        try:
            self.actuator.close()
        except Exception as e:
            self.fail(f"close() raised an exception unexpectedly: {e}")

    def test_get_tf_ops_success(self):
        self.actuator.all_node_names = ["input"]
        mock_graph = MagicMock()
        tensor = MagicMock()
        mock_graph.get_tensor_by_name.return_value = tensor

        self.actuator.sess = MagicMock()
        self.actuator.sess.graph = mock_graph

        ops = self.actuator._get_tf_ops()
        self.assertEqual(len(ops), 1)
        self.assertEqual(ops[0], tensor)

    def test_get_tf_ops_failure(self):
        self.actuator.all_node_names = ["bad_node"]
        self.actuator.sess = MagicMock()
        self.actuator.sess.graph.get_tensor_by_name.side_effect = Exception("fail")

        with self.assertRaises(MsprobeException):
            self.actuator._get_tf_ops()

    def test_build_feed_success(self):
        tensor = MagicMock()
        input_map = {"input": np.ones((1, 224, 224, 3))}

        self.actuator.sess = MagicMock()
        self.actuator.sess.graph.get_tensor_by_name.return_value = tensor

        feed_dict = self.actuator._build_feed(input_map)
        self.assertEqual(feed_dict[tensor].shape, (1, 224, 224, 3))

    def test_build_feed_failure(self):
        input_map = {"bad_input": np.zeros((1,))}

        self.actuator.sess = MagicMock()
        self.actuator.sess.graph.get_tensor_by_name.side_effect = Exception("fail")

        with self.assertRaises(MsprobeException):
            self.actuator._build_feed(input_map)

    def test_infer_success(self):
        mock_sess = MagicMock()
        mock_sess.run.return_value = ["result"]
        self.actuator._open_session = MagicMock(return_value=mock_sess)
        self.actuator._renew_all_node_names = MagicMock()
        self.actuator._get_tf_ops = MagicMock(return_value=["fake_op"])
        self.actuator._build_feed = MagicMock(return_value={"input": "fake_data"})
        self.actuator.close = MagicMock()
        result = self.actuator.infer({"input": "data"})
        self.assertEqual(result, ["result"])
        mock_sess.run.assert_called_once()

    def test_infer_failure(self):
        mock_sess = MagicMock()
        mock_sess.run.side_effect = RuntimeError("bad inference")
        self.actuator._open_session = MagicMock(return_value=mock_sess)
        self.actuator._renew_all_node_names = MagicMock()
        self.actuator._get_tf_ops = MagicMock(return_value=["fake_op"])
        self.actuator._build_feed = MagicMock(return_value={"input": "fake_data"})
        self.actuator.close = MagicMock()
        with self.assertRaises(MsprobeException) as context:
            self.actuator.infer({"input": "data"})
        self.assertIn("input shape or data", str(context.exception))


class TestFrozenGraphActuatorCPU(unittest.TestCase):
    @patch("msprobe.core.dump.tf_model.FrozenGraphActuator._import_tf")
    def test_open_session(self, mock_import_tf):
        mock_tf = MagicMock()
        mock_tf.compat.v1.Session.return_value = "mock_session"
        mock_import_tf.return_value = (mock_tf, MagicMock())
        actuator = FrozenGraphActuatorCPU("model", {}, "input")
        session = actuator._open_session()
        self.assertEqual(session, "mock_session")


class TestFrozenGraphActuatorNPU(unittest.TestCase):
    def setUp(self):
        self.kwargs = {"data_mode": ["all"], "fsf": "mock_fusion_file.txt"}
        self.actuator = FrozenGraphActuatorNPU("mock_model.pb", None, None, **self.kwargs)
        self.actuator.tf = MagicMock()
        self.actuator.rewriter_config = MagicMock()
        self.actuator.dir_pool = MagicMock()
        self.actuator.dir_pool.get_model_dir.return_value = "/mock/model_dir"
        self.actuator.dir_pool.get_rank_dir.return_value = "/mock/rank_dir"

    @patch("msprobe.core.dump.tf_model.glob")
    @patch("msprobe.core.dump.tf_model.get_name_and_ext", return_value=("mock_model", ".txt"))
    @patch("msprobe.core.dump.tf_model.join_path", side_effect=lambda *args: "/".join(args))
    @patch("msprobe.core.dump.tf_model.cann.model2json")
    def test_convert_txt2json_success(self, mock_model2json, mock_join, mock_get_name, mock_glob):
        mock_glob.return_value = ["/mock/model_dir/subdir/mock_Build.txt"]
        self.actuator.convert_txt2json()
        mock_model2json.assert_called_once_with(
            "/mock/model_dir/subdir/mock_Build.txt", "/mock/model_dir/mock_model.json"
        )

    @patch("msprobe.core.dump.tf_model.glob", return_value=[])
    def test_convert_txt2json_not_found(self, mock_glob):
        with self.assertRaises(MsprobeException) as cm:
            self.actuator.convert_txt2json()
        self.assertIn("No TXT format graph file found", str(cm.exception))

    @patch("msprobe.core.dump.tf_model.logger")
    @patch("msprobe.core.dump.tf_model.dependent.get")
    def test_open_session_with_fusion_file(self, mock_dependent_get, mock_logger):
        mock_session_cls = MagicMock()
        mock_npu_device = MagicMock()
        mock_npu_device.compat.enable_v1 = MagicMock()
        mock_dependent_get.return_value = mock_npu_device

        config_proto_mock = MagicMock()
        self.actuator.tf.compat.v1.ConfigProto.return_value = config_proto_mock
        self.actuator.tf.compat.v1.Session.return_value = "mock_session"

        custom_op = MagicMock()
        config_proto_mock.graph_options.rewrite_options.custom_optimizers.add.return_value = custom_op

        session = self.actuator._open_session()

        self.assertEqual(session, "mock_session")
        mock_npu_device.compat.enable_v1.assert_called_once()
        mock_logger.info.assert_called_with("Fusion switch settings read from mock_fusion_file.txt.")

    @patch("msprobe.core.dump.tf_model.dependent.get", return_value=None)
    def test_open_session_npu_device_not_installed(self, mock_dependent_get):
        with self.assertRaises(MsprobeException) as cm:
            self.actuator._open_session()
        self.assertIn("npu_device is properly installed", str(cm.exception))

    @patch("msprobe.core.dump.tf_model.get_net_output_nodes_from_graph_def", return_value=["node1", "node2"])
    def test_renew_all_node_names(self, mock_get_nodes):
        self.actuator.graph_def = MagicMock()
        self.actuator._renew_all_node_names()
        self.assertEqual(self.actuator.all_node_names, ["node1", "node2"])
