"""Offline reset regression; all SDK instances mocked, no hardware access."""
import threading
from unittest.mock import Mock, patch
import puppet_offline_test as fixture
from fastapi.testclient import TestClient
import server
p = fixture.puppet
for reset in (False, True):
    stop = threading.Event()
    owner = p.LeftPair(stop, Mock(), side='right')
    owner.owner_thread = Mock(is_alive=Mock(return_value=False))
    drivers = [fixture.fake_driver(), fixture.fake_driver()]
    with patch.object(p.arm, 'TrossenArmDriver', side_effect=drivers):
        owner.reconnect(clear_error=reset)
        try:
            fixture.wait_until(lambda: owner.snapshot()['mode'] == 'ready')
            assert not owner.snapshot()['enabled'] and owner.snapshot()['active'] is False
            for driver in drivers:
                assert driver.configure.call_args.args[3] is reset
                driver.set_all_positions.assert_not_called()
            try:
                owner.reconnect(True)
            except ValueError as error:
                assert 'Owner still running' in str(error)
            else:
                raise AssertionError('Overlapping owner accepted')
        finally:
            stop.set()
            owner.owner_thread.join(2)
            assert not owner.owner_thread.is_alive()
stop = threading.Event()
owner = p.LeftPair(stop, Mock(), side='right')
owner.owner_thread = Mock(is_alive=Mock(return_value=False))
failed = fixture.fake_driver()
failed.configure.side_effect = RuntimeError('Reset rejected by controller')
with patch.object(p.arm, 'TrossenArmDriver', return_value=failed):
    owner.reconnect(True)
    owner.owner_thread.join(2)
    assert 'Reset rejected by controller' in owner.snapshot()['error']
    assert owner.snapshot()['active'] is None and not owner.enabled
with patch.object(server.hub, 'right_pair') as pair:
    pair.snapshot.return_value = {'mode': 'connecting', 'enabled': False}
    client = TestClient(server.app)
    for action, clear in [('clear_error', True), ('reconnect', False)]:
        response = client.post('/api/puppet', headers={'Origin': 'http://testserver'}, json={'side':'right','action':action,'client':'reset-test','sequence':1})
        assert response.status_code == 200, response.text
        pair.reconnect.assert_called_with(clear_error=clear)
    pair.reconnect.side_effect = ValueError('Owner still running')
    response = client.post('/api/puppet', headers={'Origin':'http://testserver'},json={'side':'right','action':'clear_error','client':'reset-test','sequence':2})
    assert response.status_code == 409
print('PASS: explicit reset flag only, default reconnect false, exclusive owner, no following/motion, failure retained, API routing/409')
