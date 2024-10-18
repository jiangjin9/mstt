import unittest
from unittest.mock import patch

from msprobe.pytorch.parse_tool.cli import parse, _run_interactive_cli

class TestCli(unittest.TestCase):
    @patch('msprobe.pytorch.parse_tool.cli.InteractiveCli.cmdloop', return_value=None)
    def test_run_interactive_cli(self, mock_cmdloop):
        _run_interactive_cli()

        mock_cmdloop.assert_called_once()

    @patch('msprobe.pytorch.parse_tool.cli._run_interactive_cli')
    def test_parse(self, mock_run_interactive_cli):
        parse()

        mock_run_interactive_cli.assert_called_once()
