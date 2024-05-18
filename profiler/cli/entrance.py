#!/usr/bin/python
# -*- coding: utf-8 -*-
import logging
import click

from profiler.cli.analyze_cli import analyze_cli
from profiler.cli.complete_cli import auto_complete_cli
from profiler.cli.compare_cli import compare_cli

from profiler.advisor.version import print_version_callback, cli_version

logger = logging.getLogger()
CONTEXT_SETTINGS = dict(help_option_names=['-H', '-h', '--help'],
                        max_content_width=160)

COMMAND_PRIORITY = {
    "analyze": 1,
    "query": 2,
    "env": 3,
    "auto-completion": 4
}


class SpecialHelpOrder(click.Group):

    def __init__(self, *args, **kwargs):
        super(SpecialHelpOrder, self).__init__(*args, **kwargs)

    def list_commands_for_help(self, ctx):
        """
        reorder the list of commands when listing the help
        """
        commands = super(SpecialHelpOrder, self).list_commands(ctx)
        return [item[1] for item in sorted((COMMAND_PRIORITY.get(command, float('INF')),
                                            command) for command in commands)]

    def get_help(self, ctx):
        self.list_commands = self.list_commands_for_help
        return super(SpecialHelpOrder, self).get_help(ctx)


@click.group(context_settings=CONTEXT_SETTINGS, cls=SpecialHelpOrder)
@click.option('--version', '-V', '-v', is_flag=True,
              callback=print_version_callback, expose_value=False,
              is_eager=True, help=cli_version())
def advisor_cli(**kwargs):
    pass


advisor_cli.add_command(analyze_cli, name="analyze")
advisor_cli.add_command(auto_complete_cli, name="auto-completion")
advisor_cli.add_command(compare_cli, name="compare")

if __name__ == '__main__':
    advisor_cli.main(
        ["analyze", "all", "-d",
         r"C:\Users\admin\Downloads\llama-13B\llama-13b",
         ]
    )
