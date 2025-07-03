import unittest
from unittest.mock import ANY, MagicMock, PropertyMock, call, patch

from msprobe.common.cli import MainCommand, MsprobeException


class TestMainCommand(unittest.TestCase):
    def setUp(self):
        self.main_cmd = MainCommand()
        self.mock_second_commands = {"cmd1": MagicMock(), "cmd2": MagicMock()}
        self.main_cmd.second_commands = self.mock_second_commands

    @patch("msprobe.common.cli.ArgumentParser")
    def test_init(self, mock_argparse):
        main_cmd = MainCommand()
        mock_argparse.assert_called_once_with(prog="msprobe", description=ANY, formatter_class=ANY)
        self.assertEqual(main_cmd.subcommand_level, 1)
        self.assertIsNotNone(main_cmd.parser)
        self.assertIsNotNone(main_cmd.subparser)

    def test_register(self):
        with patch.object(MainCommand, "input_module", new_callable=PropertyMock) as mock_input_module:
            mock_input_module.return_value = "cmd1"
            mock_subparser = MagicMock()
            self.main_cmd.subparser = mock_subparser
            self.main_cmd.register()
            expected_calls = [call(name="cmd1", help=None, formatter_class=self.main_cmd.formatter_class)]
            mock_subparser.add_parser.assert_has_calls(expected_calls, any_order=True)
            self.mock_second_commands["cmd1"].add_arguments.assert_called_once()
            self.assertEqual(self.main_cmd.subcommand_level, 2)

    def test_parse(self):
        mock_args = MagicMock()
        self.main_cmd.parser.parse_args = MagicMock(return_value=mock_args)
        result = self.main_cmd.parse()
        self.assertEqual(result, mock_args)
        self.main_cmd.parser.parse_args.assert_called_once()

    @patch("msprobe.common.cli.cann.get_atb_probe_so_path")
    def test_set_env_failure(self, mock_get_so):
        mock_get_so.return_value = None
        with self.assertRaises(MsprobeException) as context:
            self.main_cmd.set_env("invalid_framework")

    @patch("msprobe.common.cli.Service")
    @patch("msprobe.common.cli.argv", ["msprobe", "invalid_service"])
    def test_execute_invalid_service(self, mock_service):
        mock_service.get.return_value = False
        args = MagicMock()
        with self.assertRaises(MsprobeException) as context:
            self.main_cmd.execute(args)
        self.assertIn(" service is not registered", str(context.exception))
