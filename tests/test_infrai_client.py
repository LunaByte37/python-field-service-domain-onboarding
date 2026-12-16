import io
import json
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

import pytest

from infrai_client import InfraiClient, InfraiError


def rate_limit(delay=None):
    headers = {} if delay is None else {"Retry-After": delay}
    return HTTPError("https://api.infrai.cc/v1/email/send", 429, "limited", headers,
                     io.BytesIO(b'{"ok":false,"error":{"code":"RATE_LIMITED"}}'))


def test_rate_limit_envelope_retries_with_fresh_header(monkeypatch):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = 200
    response.read.return_value = json.dumps({"ok": True, "data": {"message_id": "msg"}}).encode()
    with patch("infrai_client.urlopen", side_effect=[rate_limit("3"), rate_limit(), response]) as call, \
            patch("infrai_client.time.sleep") as sleep:
        assert InfraiClient().send_follow_up("recipient@example.com", "Subject", "Body") == {"message_id": "msg"}
    assert [item.args[0] for item in sleep.call_args_list] == [3.0, 2]
    requests = [item.args[0] for item in call.call_args_list]
    assert len({request.get_header("Idempotency-key") for request in requests}) == 3
    assert len({request.data for request in requests}) == 1


def test_rate_limit_stops_after_four_attempts(monkeypatch):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    with patch("infrai_client.urlopen", side_effect=[rate_limit() for _ in range(4)]) as call, \
            patch("infrai_client.time.sleep") as sleep:
        with pytest.raises(InfraiError, match="RATE_LIMITED"):
            InfraiClient().request("GET", "/dns/domain/get")
    assert call.call_count == 4
    assert sleep.call_count == 3
