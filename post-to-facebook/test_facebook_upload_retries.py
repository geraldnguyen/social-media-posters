"""Regression coverage for recoverable Facebook upload failures."""

import io
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import call, patch
from urllib.parse import quote

import requests

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / 'common'))

import post_to_facebook as facebook
from social_media_utils import configure_requests_retry, reset_requests_retry_for_tests


def response(status=200, payload=None, *, body=None, headers=None):
    result = requests.Response()
    result.status_code = status
    result._content = (body if body is not None else json.dumps(payload)).encode('utf-8')
    result.headers.update(headers or {})
    return result


class TestFacebookUploadRetries(unittest.TestCase):
    def setUp(self):
        self.retry = ''
        self.token = 'secret/token+value'
        self.data = {'upload_phase': 'transfer', 'upload_session_id': 'session123', 'start_offset': '4194304'}
        self.files = {'video_file_chunk': b'chunk bytes'}
        self.success = {'start_offset': '8388608', 'end_offset': '12582912'}
        env_patch = patch.object(facebook, 'get_optional_env_var', side_effect=lambda name, default='': self.retry if name == 'RETRY' else default)
        env_patch.start()
        self.addCleanup(env_patch.stop)
        sleep_patch = patch.object(facebook.time, 'sleep')
        self.sleep = sleep_patch.start()
        self.addCleanup(sleep_patch.stop)

    def post_chunk(self):
        return facebook._graph_api_post(
            'page/videos', self.token, data=self.data, files=self.files,
            action='transfer video chunk', timeout=300,
        )

    def test_html_error_retries_identical_chunk_and_logs_headers(self):
        error = response(502, body='<html>Sorry, something went wrong.</html>', headers={
            'Content-Type': 'text/html', 'x-fb-trace-id': 'trace123', 'x-fb-rev': 'rev123',
        })
        with patch.object(facebook.requests, 'post', side_effect=[error, response(payload=self.success)]) as post:
            with self.assertLogs(facebook.logger, level='WARNING') as logs:
                self.assertEqual(self.post_chunk(), self.success)
        self.assertEqual(post.call_count, 2)
        self.assertEqual(post.call_args_list[0], post.call_args_list[1])
        self.assertEqual(post.call_args.kwargs['files'], self.files)
        self.assertEqual(post.call_args.kwargs['data'], self.data)
        self.sleep.assert_called_once_with(2)
        output = '\n'.join(logs.output)
        for detail in ('HTTP 502', 'text/html', 'trace123', 'rev123', 'session123', '4194304', 'attempt 2/4'):
            self.assertIn(detail, output)

    def test_repeated_html_errors_stop_after_four_attempts(self):
        errors = [response(503, body='<html>Facebook error</html>') for _ in range(4)]
        with patch.object(facebook.requests, 'post', side_effect=errors) as post:
            with self.assertRaisesRegex(RuntimeError, r'session=session123.*start_offset=4194304.*after 4.*non-JSON.*HTTP 503'):
                self.post_chunk()
        self.assertEqual(post.call_count, 4)
        self.assertEqual(self.sleep.call_args_list, [call(2), call(4), call(8)])

    def test_connection_errors_and_timeouts_retry(self):
        for error in (requests.Timeout, requests.ConnectionError):
            with self.subTest(error=error.__name__):
                self.sleep.reset_mock()
                with patch.object(facebook.requests, 'post', side_effect=[error('lost response'), response(payload=self.success)]) as post:
                    self.assertEqual(self.post_chunk(), self.success)
                self.assertEqual(post.call_count, 2)
                self.sleep.assert_called_once_with(2)

    def test_timeout_exhaustion_has_upload_context(self):
        with patch.object(facebook.requests, 'post', side_effect=requests.Timeout('lost response')) as post:
            with self.assertRaisesRegex(RuntimeError, r'session=session123.*after 4.*Timeout'):
                self.post_chunk()
        self.assertEqual(post.call_count, 4)

    def test_non_retryable_transport_failure_stops_immediately(self):
        with patch.object(facebook.requests, 'post', side_effect=requests.exceptions.InvalidURL('bad URL')) as post:
            with self.assertRaisesRegex(RuntimeError, 'InvalidURL'):
                self.post_chunk()
        post.assert_called_once()
        self.sleep.assert_not_called()

    def test_retry_after_seconds(self):
        error = response(429, payload={'error': {'message': 'Slow down'}}, headers={'Retry-After': '15'})
        with patch.object(facebook.requests, 'post', side_effect=[error, response(payload=self.success)]):
            self.assertEqual(self.post_chunk(), self.success)
        self.sleep.assert_called_once_with(15)

    def test_retry_after_http_date(self):
        error = response(503, body='Unavailable', headers={'Retry-After': 'Tue, 22 Dec 2026 14:00:20 GMT'})
        with patch.object(facebook, 'datetime') as clock:
            clock.now.return_value = datetime(2026, 12, 22, 14, 0, tzinfo=timezone.utc)
            with patch.object(facebook.requests, 'post', side_effect=[error, response(payload=self.success)]):
                self.post_chunk()
        self.sleep.assert_called_once_with(20)

    def test_retry_after_is_bounded_and_invalid_values_use_backoff(self):
        for header, expected in [('999999', 120), ('invalid-date', 2), ('-10', 2)]:
            with self.subTest(header=header):
                self.sleep.reset_mock()
                error = response(503, body='Unavailable', headers={'Retry-After': header})
                with patch.object(facebook.requests, 'post', side_effect=[error, response(payload=self.success)]):
                    self.post_chunk()
                self.sleep.assert_called_once_with(expected)

    def test_transient_graph_errors_retry(self):
        for error in [{'is_transient': True, 'code': 100}, {'code': 2}, {'code': 4}]:
            with self.subTest(error=error):
                with patch.object(facebook.requests, 'post', side_effect=[response(400, {'error': error}), response(payload=self.success)]) as post:
                    self.assertEqual(self.post_chunk(), self.success)
                self.assertEqual(post.call_count, 2)

    def test_permanent_auth_and_validation_errors_do_not_retry(self):
        for status, payload, body in [(400, {'error': {'code': 190, 'message': 'Expired token'}}, None), (400, {'error': {'code': 100}}, None), (403, None, '<html>Forbidden</html>')]:
            with self.subTest(status=status, payload=payload):
                with patch.object(facebook.requests, 'post', return_value=response(status, payload, body=body)) as post:
                    with self.assertRaisesRegex(RuntimeError, 'after 1 attempt'):
                        self.post_chunk()
                post.assert_called_once()
        self.sleep.assert_not_called()

    def test_non_json_success_response_and_json_arrays_retry(self):
        for bad_response in [response(200, body='<html>Error</html>'), response(200, payload=[]), response(200, payload=None)]:
            with self.subTest(body=bad_response.text):
                with patch.object(facebook.requests, 'post', side_effect=[bad_response, response(payload=self.success)]) as post:
                    self.assertEqual(self.post_chunk(), self.success)
                self.assertEqual(post.call_count, 2)

    def test_explicit_retry_policy_replaces_default(self):
        self.retry = '1*delay(5)'
        with patch.object(facebook.requests, 'post', side_effect=[response(503, body='Unavailable'), response(503, body='Unavailable')]) as post:
            with self.assertRaisesRegex(RuntimeError, 'after 2 attempt'):
                self.post_chunk()
        self.assertEqual(post.call_count, 2)
        self.sleep.assert_called_once_with(5)

    def test_explicit_zero_disables_transfer_retries(self):
        self.retry = '0*immediately'
        with patch.object(facebook.requests, 'post', return_value=response(503, body='Unavailable')) as post:
            with self.assertRaisesRegex(RuntimeError, 'after 1 attempt'):
                self.post_chunk()
        post.assert_called_once()
        self.sleep.assert_not_called()

    def test_create_and_publish_requests_have_no_new_automatic_retries(self):
        for data in [{'message': 'Hello'}, {'upload_phase': 'start'}, {'upload_phase': 'finish'}]:
            with self.subTest(data=data):
                with patch.object(facebook.requests, 'post', return_value=response(503, body='Unavailable')) as post:
                    with self.assertRaisesRegex(RuntimeError, 'after 1 attempt'):
                        facebook._graph_api_post('page/videos', self.token, data=data, action='create or publish')
                post.assert_called_once()
        self.sleep.assert_not_called()

    def test_logs_redact_secrets_and_bound_html_preview(self):
        self.retry = '0*immediately'
        encoded_token = quote(self.token, safe='')
        error = response(503, body=f'{self.token} {encoded_token} ' + 'x' * 5000 + 'TAIL_SENTINEL', headers={
            'Set-Cookie': 'session=secret-cookie', 'Authorization': 'Bearer other-secret',
            'x-access-token': 'another-secret', 'Location': f'https://example.com/?access_token={encoded_token}',
        })
        with patch.object(facebook.requests, 'post', return_value=error):
            with self.assertLogs(facebook.logger, level='DEBUG') as logs:
                with self.assertRaises(RuntimeError):
                    self.post_chunk()
        output = '\n'.join(logs.output)
        for secret in (self.token, encoded_token, 'secret-cookie', 'other-secret', 'another-secret', 'TAIL_SENTINEL'):
            self.assertNotIn(secret, output)
        self.assertIn('[REDACTED]', output)

    def test_success_logs_response_headers_at_debug(self):
        with patch.object(facebook.requests, 'post', return_value=response(payload=self.success, headers={'x-fb-trace-id': 'trace456'})):
            with self.assertLogs(facebook.logger, level='DEBUG') as logs:
                self.assertEqual(self.post_chunk(), self.success)
        self.assertIn('trace456', '\n'.join(logs.output))
        self.sleep.assert_not_called()

    def test_global_retry_does_not_multiply_transfer_attempts(self):
        self.retry = '2*immediately'
        with patch.dict(os.environ, {'RETRY': self.retry}):
            configure_requests_retry()
            self.addCleanup(reset_requests_retry_for_tests)
            # Patch the transport, keeping both retry loops and real requests plumbing.
            with patch('requests.sessions.Session.send', side_effect=lambda *args, **kwargs: response(503, body='Unavailable')) as send:
                with self.assertRaisesRegex(RuntimeError, 'after 3 attempt'):
                    self.post_chunk()
                self.assertEqual(send.call_count, 3)
                # Suspension is reset even after failure: ordinary requests still retry.
                facebook.requests.post('https://example.com')
                self.assertEqual(send.call_count, 6)
        self.sleep.assert_not_called()


class TestFacebookUploadOffsets(unittest.TestCase):
    def test_resumable_upload_uses_server_ranges_and_recovers_failed_chunk(self):
        video = b'0123456789ab'
        results = [
            response(payload={'upload_session_id': 'session123', 'video_id': 'video123', 'start_offset': '0', 'end_offset': '3'}),
            response(payload={'start_offset': '3', 'end_offset': '8'}),
            response(502, body='<html>Facebook error</html>'),
            response(payload={'start_offset': '8', 'end_offset': '12'}),
            response(payload={'start_offset': '12', 'end_offset': '12'}),
            response(payload={'success': True}),
        ]
        with patch.object(facebook, 'get_optional_env_var', return_value=''):
            with patch.object(facebook.os.path, 'getsize', return_value=len(video)):
                with patch('builtins.open', return_value=io.BytesIO(video)):
                    with patch.object(facebook.time, 'sleep') as sleep:
                        with patch.object(facebook.requests, 'post', side_effect=results) as post:
                            result = facebook._upload_video_resumable('page', 'video.mp4', 'caption', False, 'token', 1798333200)
        self.assertEqual(result, 'video123')
        transfers = [item.kwargs for item in post.call_args_list if item.kwargs['data'].get('upload_phase') == 'transfer']
        self.assertEqual([item['data']['start_offset'] for item in transfers], ['0', '3', '3', '8'])
        self.assertEqual([item['files']['video_file_chunk'] for item in transfers], [b'012', b'34567', b'34567', b'89ab'])
        self.assertEqual(post.call_args.kwargs['data']['scheduled_publish_time'], '1798333200')
        self.assertEqual(post.call_args.kwargs['data']['published'], 'false')
        sleep.assert_called_once_with(2)

    def test_invalid_offsets_fail(self):
        for payload in [{'start_offset': '-1', 'end_offset': '3'}, {'start_offset': '4', 'end_offset': '3'}, {'start_offset': '0', 'end_offset': '13'}, {'start_offset': '3', 'end_offset': '3'}, {'start_offset': 'bad', 'end_offset': '3'}, {'start_offset': '0'}]:
            with self.subTest(payload=payload):
                with self.assertRaisesRegex(RuntimeError, 'invalid video upload offsets'):
                    facebook._video_upload_offsets(payload, 12, 0)

    def test_no_progress_and_truncated_files_do_not_finalize(self):
        for video in (b'012', b'0'):
            with self.subTest(video=video):
                with patch.object(facebook.os.path, 'getsize', return_value=12):
                    with patch('builtins.open', return_value=io.BytesIO(video)):
                        with patch.object(facebook, '_graph_api_post', side_effect=[
                            {'upload_session_id': 'session123', 'video_id': 'video123', 'start_offset': '0', 'end_offset': '3'},
                            {'start_offset': '0', 'end_offset': '3'},
                        ]) as post:
                            with self.assertRaisesRegex(RuntimeError, 'made no progress|ended before requested upload range'):
                                facebook._upload_video_resumable('page', 'video.mp4', '', True, 'token')
                self.assertNotIn('finish', [item.kwargs['data']['upload_phase'] for item in post.call_args_list])


if __name__ == '__main__':
    unittest.main()
