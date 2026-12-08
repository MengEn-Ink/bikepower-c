import unittest
from unittest.mock import Mock, patch

from bridge_board_acceptance import address_on_wire, reached_data, read_during_poll, run_trial, validate
from bridge_buttonless_windows import nvs_delta

TARGET = '4a4fceba2010'
PEER = {'address': TARGET, 'addr_type': 0, 'candidate': 32, 'rssi': -50}
DATA = {'address': TARGET, 'addr_type': 0, 'state': 5, 'temporary': True, 'connected': True,
        'tested': True, 'valid': True, 'test_samples': 2, 'raw_power': 250, 'cadence': 85}


class AcceptanceCases(unittest.TestCase):
    def test_exact_mac_and_real_data(self):
        self.assertEqual(address_on_wire('10:20:BA:CE:4F:4A'), TARGET)
        with self.assertRaises(ValueError):
            address_on_wire('BP_4F4A')
        self.assertTrue(reached_data(DATA))
        for k, v in [('valid', False), ('test_samples', 1), ('raw_power', 0), ('cadence', 0)]:
            self.assertFalse(reached_data({**DATA, k: v}))

    def trial(self, reports):
        scans = iter([{'devices': [{**PEER, 'candidate': 16}]},
                      {'devices': [{**PEER, 'candidate': 16}, {**PEER, 'addr_type': 1}]},
                      {'devices': [PEER]}])
        values = iter([*reports, {'state': 0, 'connected': False}])
        def call(path, body=None):
            if body is not None:
                return {'ok': True}
            if path == 'bridge/scan':
                return next(scans)
            return {'bridge': next(values)}
        def wait(read, _timeout):
            for _ in range(12):
                value = read()
                if value is not None:
                    return value
            raise TimeoutError('fixture timeout')
        api = Mock(side_effect=call)
        row = run_trial(api, TARGET, 0, 1, wait=wait, clock=lambda: 0)
        api.assert_any_call('bridge/control', {'action': 'test', 'candidate': 32})
        api.assert_any_call('bridge/control', {'action': 'stop'})
        return row

    def test_three_fresh_observations_same_peer(self):
        frames = [{**DATA, 'age_ms': n} for n in (150, 250, 25, 250, 10)]
        row = self.trial([{'temporary': True, 'address': 'other', 'state': 9}, *frames])
        self.assertEqual(row['status'], 'PASS')
        self.assertEqual(len(row['fresh_observations']), 3)

    def test_subscription_error_is_not_success(self):
        row = self.trial([{**DATA, 'state': 9, 'failure': 5, 'error': 261}])
        self.assertEqual(row['status'], 'FAIL')
        self.assertEqual(row['last']['failure'], 5)

    def test_transient_read_error_is_recorded(self):
        api = Mock(side_effect=[OSError('timeout'), {'bridge': DATA}])
        errors = []
        self.assertIsNone(read_during_poll(api, 'runtime', errors))
        self.assertEqual(read_during_poll(api, 'runtime', errors), {'bridge': DATA})
        self.assertEqual(errors, ['timeout'])

    def test_nvs_bindings_are_not_treated_as_calibration(self):
        left = {('phy', 'cal'): b'1', ('nimble_bond', 'peer_sec_1'): b'2'}
        self.assertTrue(nvs_delta(left, {**left, ('phy', 'cal'): b'3'})['non_phy_nvs_unchanged'])
        right = {('phy', 'cal'): b'3', ('nimble_bond', 'peer_sec_2'): b'4'}
        diff = nvs_delta(left, right)
        self.assertFalse(diff['non_phy_nvs_unchanged'])
        self.assertEqual(diff['bond_record_changes'], {'added': ['peer_sec_2'],
                                                       'removed': ['peer_sec_1'], 'updated': []})

    def test_renew_plain_number_and_restore_even_when_failed(self):
        def call(path, body=None):
            return {'runtime': {'bridge': DATA}, 'state': {'config': {'cycling_source': 1}},
                    'renew': 300, 'bridge/control': {'ok': True}}[path]
        api = Mock(side_effect=call)
        with patch('bridge_board_acceptance.run_trial', return_value={'status': 'FAIL'}) as trial:
            report = validate(api, TARGET, 0, 1)
        trial.assert_called_once()
        api.assert_any_call('bridge/control', {'action': 'resume'})
        self.assertTrue(report['configuration_unchanged'])
        self.assertEqual(report['status'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
