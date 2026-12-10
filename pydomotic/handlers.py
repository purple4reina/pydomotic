import logging
import time
import traceback

from .exceptions import PyDomoticComponentRunError
from .parsers import parse_yaml
from .triggers import WebhookTrigger

logger = logging.getLogger(__name__)

class Handler(object):

    def __init__(self, config_file=None):
        self.components, _ = parse_yaml(config_file=config_file)

    def __call__(self):
        self.run_components()

    def run_components(self, components=None):
        if components is None:
            components = self.components
        components, failed = [c for c in components if c.enabled], []
        attempts = 3

        while components and attempts:
            attempts -= 1
            for component in components:
                try:
                    component.run()
                except Exception:
                    exc = ''.join(traceback.format_exc())
                    logger.error(
                        f'failure running component {component.name}, '
                        f'{attempts} remaining attempts\n{exc}')
                    failed.append(component)

            if failed and attempts:
                time.sleep(0.25)
            components, failed = failed, []

        if components:
            raise PyDomoticComponentRunError(
                    f'one or more components failed after 3 attempts: '
                    f'{", ".join(c.name for c in components)}')

class LambdaHandler(Handler):

    ok_response = {
            'statusCode': 200,
            'body': '{"status":"ok"}',
    }
    unauthorized_response = {
            'statusCode': 401,
            'body': '{"status":"unauthorized"}',
    }
    not_found_response = {
            'statusCode': 404,
            'body': '{"status":"not found"}',
    }

    def __init__(self, config_file=None, s3=None):
        self.components, context = parse_yaml(config_file=config_file, s3=s3)
        self.webhook_sensor = context.webhook_sensor

    def __call__(self, event, context):
        self.webhook_sensor.set_webhook_request(event)
        if not self.webhook_sensor.is_request:
            self.run_components(
                    [c for c in self.components if not _webhooks(c)])
            return self.ok_response

        matched = [c for c in self.components
                if any(t.matches_path() for t in _webhooks(c))]
        if not matched:
            return self.not_found_response
        allowed = [c for c in matched
                if any(t.matches_path() and t.authorized() for t in _webhooks(c))]
        if not allowed:
            return self.unauthorized_response
        self.run_components(allowed)
        return self.ok_response

def _webhooks(component):
    return [t for t in component.ifs if isinstance(t, WebhookTrigger)]

class CommandLineHandler(Handler):

    def __init__(self):
        args = self.parse_args()
        super().__init__(config_file=args.config_file)

    def parse_args(self):
        import argparse
        parser = argparse.ArgumentParser(
                prog='python -m pydomotic',
                description='run pydomotic components',
        )
        parser.add_argument(
                '-c', '--config-file',
                help=('path to config file, will default to pydomotic.yaml '
                        'if no other config setting is found'),
        )
        return parser.parse_args()
