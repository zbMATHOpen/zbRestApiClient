from http.client import IncompleteRead
from io import BytesIO
import logging
from types import SimpleNamespace
from typing import Any, Optional, Union
from unittest.mock import Mock, call

from pydantic import BaseModel, ValidationError
import pytest
from urllib3 import HTTPConnectionPool, HTTPResponse
from urllib3.exceptions import (
    MaxRetryError,
    NewConnectionError,
    ProtocolError,
    ReadTimeoutError,
)
from urllib3.util import Retry

import zbmath_client.client as client_module
from zbmath_client.client import Resource, ResourceConfig, ZbMATHClientV1
from zbmath_client.exceptions import ZbMATHAPIError, ZbMATHClientError
from zbmath_client.generated.exceptions import ApiException, OpenApiException


def make_resource(
    method: Mock,
    request_retries: Optional[Union[int, Retry]] = None,
    rate_limiter: Optional[Mock] = None,
) -> Resource[Any, Any, Any]:
    return Resource(
        ResourceConfig(method, method, method, method),
        request_timeout=(1.0, 2.0),
        request_retries=request_retries,
        rate_limiter=rate_limiter,
    )


@pytest.fixture(autouse=True)
def backoff_sleep(monkeypatch: pytest.MonkeyPatch) -> Mock:
    sleeper = Mock()
    monkeypatch.setattr(client_module, "sleep", sleeper)
    return sleeper


def test_success_does_not_retry(backoff_sleep, caplog) -> None:
    method = Mock(return_value=object())
    limiter = Mock()
    resource = make_resource(method, 3, limiter)

    assert resource.get("123") is method.return_value
    method.assert_called_once_with("123", _request_timeout=(1.0, 2.0))
    limiter.assert_called_once_with()
    backoff_sleep.assert_not_called()
    assert not caplog.records


@pytest.mark.parametrize("policy", [1, Retry(total=1, read=1)])
@pytest.mark.parametrize(
    "failure",
    [
        ProtocolError("broken connection"),
        IncompleteRead(b"partial", 10),
        ReadTimeoutError(None, "/", "body read timed out"),
    ],
)
@pytest.mark.parametrize("operation", ["info", "get", "search",
                                       "structured_search"])
def test_read_failure_then_success(policy, failure, operation) -> None:
    result = object()
    method = Mock(side_effect=[failure, result])
    resource = make_resource(method, policy)
    args = () if operation in {"info", "structured_search"} else ("query",)

    assert getattr(resource, operation)(*args) is result
    assert method.call_args_list == [
        call(*args, _request_timeout=(1.0, 2.0), **(
            {"page": 0, "results_per_page": 100}
            if operation in {"search", "structured_search"} else {}
        )),
    ] * 2


@pytest.mark.parametrize(
    ("policy", "retries"),
    [
        (0, 0), (1, 1), (3, 3),
        (Retry(total=3, read=1), 1),
        (Retry(total=1, read=3), 1),
        (Retry(total=None, read=2), 2),
        (Retry(total=2, connect=0), 2),
        (Retry(total=2, connect=False), 2),
        (Retry(total=2, other=0), 2),
    ],
)
@pytest.mark.parametrize("error_type", [ProtocolError, IncompleteRead])
def test_exact_retry_limit_preserves_original_error(
    policy, retries, error_type, backoff_sleep,
) -> None:
    cause = OSError("underlying failure")
    failure = error_type(b"partial", 10)
    failure.__cause__ = cause
    method = Mock(side_effect=failure)
    resource = make_resource(method, policy)

    with pytest.raises(error_type) as caught:
        resource.get("123")

    assert caught.value is failure
    assert caught.value.__cause__ is cause
    assert method.call_count == retries + 1
    # These policies all have zero backoff.
    backoff_sleep.assert_not_called()


@pytest.mark.parametrize(
    "policy",
    [
        None, False, -1, 0, Retry(total=False), Retry(total=0),
        Retry(total=3, read=False), Retry(total=3, read=0),
        Retry(total=3, allowed_methods={"POST"}),
    ],
)
def test_disabled_request_retries(policy, backoff_sleep, caplog) -> None:
    failure = ProtocolError("broken")
    method = Mock(side_effect=failure)

    with pytest.raises(ProtocolError) as caught:
        make_resource(method, policy).get("123")

    assert caught.value is failure
    method.assert_called_once()
    backoff_sleep.assert_not_called()
    assert not caplog.records


@pytest.mark.parametrize("allowed_methods", [None, frozenset(), {"GET"}])
def test_get_allowed_by_policy(allowed_methods) -> None:
    method = Mock(side_effect=[ProtocolError("broken"), "ok"])
    resource = make_resource(
        method, Retry(total=1, allowed_methods=allowed_methods),
    )
    assert resource.get("123") == "ok"


@pytest.mark.parametrize(
    "policy", [Retry(total=None), Retry(total=None, connect=2)],
)
def test_unbounded_policy_retries_until_success(policy, caplog) -> None:
    method = Mock(side_effect=[ProtocolError("a"), ProtocolError("b"), "ok"])

    assert make_resource(method, policy).get("123") == "ok"
    assert method.call_count == 3
    assert len(caplog.records) == 2
    assert "retry=2 backoff=0.000s" in caplog.messages[1]


@pytest.mark.parametrize("status", [400, 429, 500, 502, 503, 504])
def test_http_exceptions_are_not_retried(status) -> None:
    failure = ApiException(status=status, reason="Result window is too large")
    method = Mock(side_effect=failure)
    policy = Retry(total=3, status_forcelist=[400, 429, 500, 502, 503, 504])

    with pytest.raises(ZbMATHAPIError) as caught:
        make_resource(method, policy).get("123")

    assert caught.value.status == status
    assert caught.value.__cause__ is failure
    method.assert_called_once()


@pytest.mark.parametrize(
    "failure",
    [
        MaxRetryError(None, "/", ProtocolError("transport exhausted")),
        NewConnectionError(None, "connection failed"),
        ValueError("bad value"), OSError("other IO error"),
    ],
)
def test_other_errors_are_not_retried(failure) -> None:
    method = Mock(side_effect=failure)
    with pytest.raises(type(failure)) as caught:
        make_resource(method, 3).get("123")
    assert caught.value is failure
    method.assert_called_once()


def test_existing_client_error_translation_is_preserved() -> None:
    class Payload(BaseModel):
        value: int

    with pytest.raises(ValidationError) as caught:
        Payload(value="invalid")

    for failure in (OpenApiException("invalid response"), caught.value):
        method = Mock(side_effect=failure)
        with pytest.raises(ZbMATHClientError) as translated:
            make_resource(method, 3).get("123")
        assert translated.value.__cause__ is failure
        method.assert_called_once()


def test_backoff_logging_and_fresh_budget(backoff_sleep, caplog) -> None:
    policy = Retry(total=3, read=2, backoff_factor=1, backoff_max=1.5)
    original = policy.__dict__.copy()
    method = Mock(
        __name__="search_documents",
        side_effect=[ProtocolError("a"), ProtocolError("b"), "first",
                     ProtocolError("c"), "second"],
    )
    resource = make_resource(method, policy)

    with caplog.at_level(logging.WARNING, logger="zbmath_client.client"):
        assert resource.get("123") == "first"
        assert resource.get("456") == "second"

    backoff_sleep.assert_called_once_with(1.5)
    assert policy.__dict__ == original
    assert len(caplog.records) == 3
    assert (
        "Retrying search_documents after ProtocolError" in caplog.messages[0]
    )


def test_backoff_jitter_is_computed_once(monkeypatch, backoff_sleep) -> None:
    random = Mock(return_value=0.5)
    monkeypatch.setattr("urllib3.util.retry.random.random", random)
    method = Mock(side_effect=[ProtocolError("a"), ProtocolError("b"), "ok"])
    policy = Retry(total=2, backoff_factor=1, backoff_jitter=1)

    assert make_resource(method, policy).get("123") == "ok"
    backoff_sleep.assert_called_once_with(2.5)
    random.assert_called_once_with()


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("max_results", [None, 3, 4])
def test_pagination_retries_only_failed_page(structured, max_results) -> None:
    def page(items):
        return SimpleNamespace(
            result=items, status=SimpleNamespace(nr_total_results=4),
        )

    method = Mock(side_effect=[page(["a", "b"]), ProtocolError("page 1"),
                               page(["c", "d"])])
    resource = make_resource(method, 1)
    results = list(
        resource.iter_structured_search(
            author_name="Smith", results_per_page=2, max_results=max_results,
        ) if structured else resource.iter_search(
            "au:Smith", results_per_page=2, max_results=max_results,
        )
    )

    assert results == ["a", "b", "c", "d"][:max_results]
    pages = [entry.kwargs["page"] for entry in method.call_args_list]
    assert pages == [0, 1, 1]
    assert method.call_args_list[1] == method.call_args_list[2]


def test_rate_limiter_precedes_every_attempt() -> None:
    events = Mock()
    events.request.side_effect = [ProtocolError("broken"), "ok"]
    resource = make_resource(events.request, 1, events.limit)

    assert resource.get("123") == "ok"
    assert events.mock_calls == [
        call.limit(), call.request("123", _request_timeout=(1.0, 2.0)),
        call.limit(), call.request("123", _request_timeout=(1.0, 2.0)),
    ]


class BrokenBody(BytesIO):
    def read(self, *args, **kwargs):
        raise IncompleteRead(b"partial", 10)


@pytest.mark.parametrize(
    "resource_name", ["author", "classification", "document", "serial",
                      "software"],
)
def test_generated_deferred_read_retries_and_shared_rate_limit(
    monkeypatch, fake_clock, resource_name,
) -> None:
    body = BrokenBody()
    pool, connection = Mock(), Mock()
    original_response = Mock(close=body.close, isclosed=lambda: body.closed)
    broken = HTTPResponse(
        body=body, status=200, preload_content=False,
        original_response=original_response, pool=pool, connection=connection,
    )
    responses = [broken] + [HTTPResponse(
        body=b'{"ok": true}', status=200,
        headers={"Content-Type": "application/json"}, preload_content=False,
    ) for _ in range(2)]
    with ZbMATHClientV1(
        retries=0, request_retries=1, requests_per_second=2.0,
    ) as client:
        request = Mock(side_effect=responses)
        monkeypatch.setattr(client.api_client.rest_client.pool_manager,
                            "request", request)

        assert getattr(client, resource_name).info() == {"ok": True}
        assert client.document.info() == {"ok": True}
        assert client.configuration.retries == 0

    assert request.call_count == 3
    assert fake_clock.sleeps == [0.5, 0.5]
    assert all(not entry.kwargs["preload_content"]
               for entry in request.call_args_list)
    assert broken.closed
    connection.close.assert_called_once_with()
    pool._put_conn.assert_called_once_with(connection)


@pytest.mark.parametrize("status", [429, 502])
def test_separate_transport_and_request_budgets(
    monkeypatch, fake_clock, status,
) -> None:
    # Run urllib3's real status-retry loop with mocked connections only.
    transport_policy = Retry(
        total=1, status_forcelist=[429, 502], respect_retry_after_header=True,
    )
    transport_sleep = Mock()
    monkeypatch.setattr("urllib3.util.retry.time.sleep", transport_sleep)
    pool = HTTPConnectionPool("example.test", retries=transport_policy)
    monkeypatch.setattr(pool, "_get_conn", Mock(return_value=Mock()))
    monkeypatch.setattr(pool, "_put_conn", Mock())
    responses = iter([
        (status, BytesIO(b"proxy error")), (200, BrokenBody()),
        (status, BytesIO(b"proxy error")), (200, BytesIO(b'{"ok": true}')),
    ])

    def make_request(*args, **kwargs):
        status, body = next(responses)
        return HTTPResponse(
            body=body, status=status, preload_content=False,
            headers={"Content-Type": "application/json", "Retry-After": "2"},
            retries=kwargs["retries"],
        )

    request = Mock(side_effect=make_request)
    monkeypatch.setattr(pool, "_make_request", request)
    with ZbMATHClientV1(
        retries=transport_policy, request_retries=1,
    ) as client:
        monkeypatch.setattr(
            client.api_client.rest_client.pool_manager, "connection_from_host",
            Mock(return_value=pool),
        )
        assert client.document.info() == {"ok": True}
        assert client.configuration.retries is transport_policy

    assert request.call_count == 4
    assert transport_policy.total == 1
    assert transport_policy.history == ()
    assert transport_sleep.call_args_list == [call(2), call(2)]
    # Only the two wrapper attempts pass through the rate limiter.
    assert fake_clock.sleeps == [1.0]
