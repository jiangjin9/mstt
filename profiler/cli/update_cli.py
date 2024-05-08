from urllib import parse

import click

from profiler.advisor.common import constant
from profiler.advisor.config.config import Config
from profiler.advisor.utils.tools import CONTEXT_SETTINGS, ClickAliasedGroup
from profiler.advisor.utils.utils import debug_option, request_with_retry


@click.group(name="update", cls=ClickAliasedGroup)
def update_cli(**kwargs):
    """Update operation command, such as update rule and specify save path."""
    pass


@update_cli.command(context_settings=CONTEXT_SETTINGS,
                    name="rule",
                    short_help='Update the ma-advisor rules on the terminal. The default save path is '
                               '"~/rules/cloud/". If user want to specify the save path, please use the environment '
                               'variable "ADVISOR_RULE_PATH"')
@click.option('--region', '-r', type=click.Choice(constant.CLOUD_RULE_REGION_LIST), required=True,
              default=constant.DEFAULT_CLOUD_RULE_REGION,
              help='Specifies the region where the rule file is downloaded.')
@debug_option
def update_rule(**kwargs) -> None:
    """
    Download the latest rule yaml file.
    """
    region_name = kwargs.get("region")
    rule_bucket = Config().config.get(constant.RULE_BUCKET, region_name)
    rule_endpoint_suffix = constant.COMMON_ENDPOINT_SUFFIX.format(region_name)
    if region_name in constant.INNER_REGION_LIST:
        rule_endpoint_suffix = constant.INNER_ENDPOINT_SUFFIX.format(region_name)

    obs_url = constant.HTTPS_PREFIXES + rule_bucket + "." + rule_endpoint_suffix
    obs_url = parse.urljoin(obs_url, constant.COMMON_YAML_DIR)
    for file_name in constant.CLOUD_YAML_NAME_LIST:
        url = parse.urljoin(obs_url, file_name)
        request_with_retry(url, region_name)
