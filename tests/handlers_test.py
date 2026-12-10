import pytest

from pydomotic.handlers import Handler, LambdaHandler, PyDomoticComponentRunError

def test_handler___call___passes(mock_enabled_component, mock_disabled_component):
    handler = Handler()
    handler.components = [mock_enabled_component, mock_disabled_component]
    handler()
    assert mock_enabled_component.run_called == 1, (
            'enabled component.run not called once')
    assert not mock_disabled_component.run_called, 'disabled component.run called'

def test_handler___call___fails_once(mock_once_failing_component, patched_sleep):
    handler = Handler()
    handler.components = [mock_once_failing_component]
    handler()
    assert mock_once_failing_component.run_called == 2, (
            'enabled component.run not called two times')
    assert patched_sleep.times_slept == 1, 'wrong number of times slept'

def test_handler___call___fails_thrice(mock_thrice_failing_component, patched_sleep):
    handler = Handler()
    handler.components = [mock_thrice_failing_component]

    try:
        handler()
    except PyDomoticComponentRunError:
        assert mock_thrice_failing_component.run_called == 3, (
                'enabled component.run not called three times')
        assert patched_sleep.times_slept == 2, 'wrong number of times slept'
    else:
        raise AssertionError('should have raised PyDomoticComponentRunError')

def test_lambda_handler___call___passes(mock_enabled_component,
        mock_disabled_component):
    handler = LambdaHandler()
    handler.components = [mock_enabled_component, mock_disabled_component]
    handler({}, {})
    assert mock_enabled_component.run_called == 1, (
            'enabled component.run not called once')
    assert not mock_disabled_component.run_called, 'disabled component.run called'

def test_lambda_handler___call___fails_once(mock_once_failing_component,
        patched_sleep):
    handler = LambdaHandler()
    handler.components = [mock_once_failing_component]
    handler({}, {})
    assert mock_once_failing_component.run_called == 2, (
            'enabled component.run not called two times')
    assert patched_sleep.times_slept == 1, 'wrong number of times slept'

def test_lambda_handler___call___fails_thrice(mock_thrice_failing_component,
        patched_sleep):
    handler = LambdaHandler()
    handler.components = [mock_thrice_failing_component]

    try:
        handler({}, {})
    except PyDomoticComponentRunError:
        assert mock_thrice_failing_component.run_called == 3, (
                'enabled component.run not called three times')
        assert patched_sleep.times_slept == 2, 'wrong number of times slept'
    else:
        raise AssertionError('should have raised PyDomoticComponentRunError')

from pydomotic.components import Component
from pydomotic.triggers import WebhookTrigger

class _CountingAction(object):
    name = '_CountingAction'
    def __init__(self):
        self.runs = 0
    def run(self):
        self.runs += 1

class _TrueTrigger(object):
    name = '_TrueTrigger'
    def check(self):
        return True

def _webhook_handler(*specs):
    """specs: (path or None, token, extra_triggers) per component."""
    handler = LambdaHandler.__new__(LambdaHandler)
    from pydomotic.sensors import WebhookSensor
    handler.webhook_sensor = WebhookSensor()
    handler.components, actions = [], []
    for num, (path, token, extra) in enumerate(specs):
        action = _CountingAction()
        ifs = list(extra)
        if path is not None:
            ifs.append(WebhookTrigger(path, handler.webhook_sensor, token=token))
        # action in then and else: runs counts whether the component ran at all
        handler.components.append(Component(f'c{num}', ifs, [action], [action]))
        actions.append(action)
    return handler, actions

def _request(path, method='POST', authorization=None):
    event = {'requestContext': {'http': {'path': path, 'method': method}}}
    if authorization is not None:
        event['headers'] = {'authorization': authorization}
    return event

def _runs(actions):
    return [a.runs for a in actions]

def test_lambda_handler_schedule_skips_webhook_components():
    handler, actions = _webhook_handler(
            (None, None, [_TrueTrigger()]),
            ('/a', None, []),
            ('/a', None, [_TrueTrigger()]),
    )
    resp = handler({}, {})
    assert resp['statusCode'] == 200, 'wrong status'
    assert _runs(actions) == [1, 0, 0], 'wrong components ran'

def test_lambda_handler_webhook_runs_only_matching():
    handler, actions = _webhook_handler(
            ('/a', None, []), ('/b', None, []), (None, None, []))
    resp = handler(_request('/a'), {})
    assert resp['statusCode'] == 200, 'wrong status'
    assert _runs(actions) == [1, 0, 0], 'wrong components ran'

@pytest.mark.parametrize('event', (_request('/zzz'), _request('/a', 'GET')))
def test_lambda_handler_webhook_unknown_path_404(event):
    handler, actions = _webhook_handler(('/a', None, []), (None, None, []))
    resp = handler(event, {})
    assert resp['statusCode'] == 404, 'wrong status'
    assert _runs(actions) == [0, 0], 'components should not run'

@pytest.mark.parametrize('authorization,status,runs', (
        (None, 401, 0),
        ('Bearer u', 401, 0),
        ('Bearer t', 200, 1),
))
def test_lambda_handler_webhook_bad_token_401(authorization, status, runs):
    handler, actions = _webhook_handler(('/a', 't', []))
    resp = handler(_request('/a', authorization=authorization), {})
    assert resp['statusCode'] == status, 'wrong status'
    assert _runs(actions) == [runs], 'wrong components ran'

def test_lambda_handler_webhook_mixed_auth():
    handler, actions = _webhook_handler(('/a', 't', []), ('/a', None, []))
    resp = handler(_request('/a'), {})
    assert resp['statusCode'] == 200, 'wrong status'
    assert _runs(actions) == [0, 1], 'wrong components ran'
