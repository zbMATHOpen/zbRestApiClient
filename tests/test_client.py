from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional
from unittest.mock import MagicMock, call

from pydantic import BaseModel, ValidationError
import pytest

from zbmath_client import get_zbmath_client
import zbmath_client.client as client_module
from zbmath_client.client import (
    Resource,
    ResourceConfig,
    ZbMATHClientV1,
)
from zbmath_client.exceptions import (
    ZbMATHAPIError,
    ZbMATHClientError,
    ZbMATHVersionNotImplementedError,
)
from zbmath_client.generated.exceptions import ApiException, OpenApiException


def test_get_zbmath_client() -> None:
    client = get_zbmath_client()
    assert client is ZbMATHClientV1


def test_get_zbmath_client_version_1() -> None:
    client = get_zbmath_client(version=1)
    assert client is ZbMATHClientV1

    client = get_zbmath_client(version="1")
    assert client is ZbMATHClientV1


def test_get_zbmath_client_version_not_implementes() -> None:
    with pytest.raises(ZbMATHVersionNotImplementedError):
        get_zbmath_client(version="not implemented")

@dataclass
class MockedStatus:
    nr_total_results: int


class MockedResponse:
    def __init__(
        self,
        result: list[Any],
        total: Optional[int] = None,
    ) -> None:
        self.result = result
        self.status = MockedStatus(nr_total_results=total)


@pytest.fixture()
def mock_generated_apis(
    monkeypatch: pytest.MonkeyPatch,
    fake_clock,
) -> dict[str, MagicMock]:
    apis = {
        "author": MagicMock(name="author_api"),
        "classification": MagicMock(name="classification_api"),
        "document": MagicMock(name="document_api"),
        "serial": MagicMock(name="serial_api"),
        "software": MagicMock(name="software_api"),
    }

    monkeypatch.setattr(
        client_module,
        "V1AuthorApi",
        MagicMock(return_value=apis["author"]),
    )
    monkeypatch.setattr(
        client_module,
        "V1ClassificationApi",
        MagicMock(return_value=apis["classification"]),
    )
    monkeypatch.setattr(
        client_module,
        "V1DocumentApi",
        MagicMock(return_value=apis["document"]),
    )
    monkeypatch.setattr(
        client_module,
        "V1SerialApi",
        MagicMock(return_value=apis["serial"]),
    )
    monkeypatch.setattr(
        client_module,
        "V1SoftwareApi",
        MagicMock(return_value=apis["software"]),
    )
    return apis


@pytest.mark.parametrize(
    ("resource_name", "expected_methods"),
    [
        (
            "author",
            (
                "intro_author_get",
                "get_author_by_zbmath_code_author_code_get",
                "get_author_by_syntax_string_author_search_get",
            ),
        ),
        (
            "classification",
            (
                "intro_classification_get",
                "get_classification_by_msc2020_code_classification_code_get",
                "get_msc2020_by_syntax_string_classification_search_get",
            ),
        ),
        (
            "document",
            (
                "intro_document_get",
                "get_document_by_zbmath_id_document_id_get",
                "get_document_by_syntax_string_document_search_get",
            ),
        ),
        (
            "serial",
            (
                "intro_serial_get",
                "get_serial_by_id_serial_id_get",
                "get_serial_by_syntax_string_serial_search_get",
            ),
        ),
        (
            "software",
            (
                "intro_software_get",
                "get_software_by_id_software_id_get",
                "get_software_by_syntax_string_software_search_get",
            ),
        ),
    ],
)
def test_resource_methods(
    mock_generated_apis,
    resource_name: str,
    expected_methods: tuple[str, str, str],
) -> None:
    api = mock_generated_apis[resource_name]
    info_response = {"response": "info"}
    get_response = {"response": "get"}
    search_response = {"response": "search"}
    getattr(api, expected_methods[0]).return_value = info_response
    getattr(api, expected_methods[1]).return_value = get_response
    getattr(api, expected_methods[2]).return_value = search_response

    client = ZbMATHClientV1(timeout=(1.0, 2.0))
    resource = getattr(client, resource_name)

    info = resource.info()
    get = resource.get("test_id")
    search = resource.search("any:Algebra", page=2, results_per_page=3)

    assert info is info_response
    assert get is get_response
    assert search is search_response
    getattr(api, expected_methods[0]).assert_called_once_with(
        _request_timeout=(1.0, 2.0),
    )
    getattr(api, expected_methods[1]).assert_called_once_with(
        "test_id",
        _request_timeout=(1.0, 2.0),
    )
    getattr(api, expected_methods[2]).assert_called_once_with(
        "any:Algebra",
        page=2,
        results_per_page=3,
        _request_timeout=(1.0, 2.0),
    )


def test_init_resources(
    mock_generated_apis,
) -> None:
    client = ZbMATHClientV1()

    assert client.api_client.configuration is client.configuration
    client_module.V1AuthorApi.assert_called_once_with(client.api_client)
    client_module.V1ClassificationApi.assert_called_once_with(client.api_client)
    client_module.V1DocumentApi.assert_called_once_with(client.api_client)
    client_module.V1SerialApi.assert_called_once_with(client.api_client)
    client_module.V1SoftwareApi.assert_called_once_with(client.api_client)


def test_user_agent_default(
    mock_generated_apis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        client_module,
        "package_version",
        lambda distribution_name: "1.2.3",
    )

    client = ZbMATHClientV1()

    assert (
        client.api_client.user_agent
        == "zbMATH Open REST Client/1.2.3/python"
    )


def test_configuration(mock_generated_apis) -> None:
    client = ZbMATHClientV1(
        host="https://example.test/api",
        retries=7,
        user_agent="zbmath-client-test",
    )

    assert client.configuration.host == "https://example.test/api"
    assert client.configuration.retries == 7
    assert client.api_client.user_agent == "zbmath-client-test"


def test_rate_limit_cannot_be_disabled(mock_generated_apis) -> None:
    with pytest.raises(ValueError, match="positive number"):
        ZbMATHClientV1(requests_per_second=None)


def test_all_resources_share_the_rate_limit(
    mock_generated_apis,
    fake_clock,
) -> None:
    client = ZbMATHClientV1(requests_per_second=2.0)
    for resource in (
        client.author, client.classification, client.document,
        client.serial, client.software,
    ):
        resource.info()
    assert fake_clock.sleeps == [0.5] * 4


def test_structured_search_with_unknown_field() -> None:
    def structured_search(
        *,
        page: int = 0,
        results_per_page: int = 100,
        author_name: Optional[str] = None,
    ) -> object:
        return {"author_name": author_name}

    resource = Resource(
        ResourceConfig(
            info_method=MagicMock(),
            get_method=MagicMock(),
            search_method=MagicMock(),
            structured_search_method=structured_search,
        )
    )

    with pytest.raises(
        TypeError,
        match="unexpected keyword argument 'issn'",
    ):
        resource.structured_search(issn="0003-486X")

    with pytest.raises(
        TypeError,
        match="unexpected keyword argument 'issn'",
    ):
        resource.structured_search(issn=None)


def test_document_structured_search_field_aliases(
    mock_generated_apis,
) -> None:
    client = ZbMATHClientV1()
    structured_search = mock_generated_apis[
        "document"
    ].get_document_by_field_document_structured_search_get

    client.document.structured_search(
        arxiv_id="2401.12345",
        zbmath_id="12345",
    )

    structured_search.assert_called_once_with(
        page=0,
        results_per_page=100,
        ar_xiv_id="2401.12345",
        zb_math_open_document_id="12345",
    )


def test_iter_search(
    mock_generated_apis,
) -> None:
    client = ZbMATHClientV1()

    search_method = mock_generated_apis[
        "document"
    ].get_document_by_syntax_string_document_search_get
    search_method.side_effect = [
        MockedResponse(["a", "b"], total=6),
        MockedResponse(["c", "d"], total=6),
        MockedResponse(["e", "f"], total=6),
    ]

    results = list(client.document.iter_search("au:Noether"))

    assert results == ["a", "b", "c", "d", "e", "f"]
    assert search_method.call_args_list == [
        call("au:Noether", page=0, results_per_page=100),
        call("au:Noether", page=1, results_per_page=100),
        call("au:Noether", page=2, results_per_page=100),
    ]


def test_iter_search_max_results(
    mock_generated_apis,
) -> None:
    client = ZbMATHClientV1()

    search_method = mock_generated_apis[
        "document"
    ].get_document_by_syntax_string_document_search_get

    search_method.side_effect = [
        MockedResponse(["a", "b"], total=6),
        MockedResponse(["c", "d"], total=6),
        MockedResponse(["e", "f"], total=6),
    ]
    results = list(client.document.iter_search("au:Noether", max_results=3))

    assert results == ["a", "b", "c"]
    assert search_method.call_args_list == [
        call("au:Noether", page=0, results_per_page=100),
        call("au:Noether", page=1, results_per_page=100),
    ]


def test_iter_search_max_results_zero(
        mock_generated_apis,
) -> None:
    client = ZbMATHClientV1()

    search_method = mock_generated_apis[
        "document"
    ].get_document_by_syntax_string_document_search_get

    # max_results = 0 returns an empty list
    search_method.side_effect = [
        MockedResponse(["a", "b"], total=6),
        MockedResponse(["c", "d"], total=6),
        MockedResponse(["e", "f"], total=6),
    ]
    assert list(client.document.iter_search("au:Noether", max_results=0)) == []
    search_method.assert_not_called()


def test_iter_search_max_results_negative(
    mock_generated_apis,
) -> None:
    client = ZbMATHClientV1()

    # negative max_results value give an ZbMATHClientError
    with pytest.raises(
        ZbMATHClientError,
        match="max_results must be greater than or equal to 0",
    ):
        list(client.document.iter_search("au:Noether", max_results=-1))


def test_api_exception(
    mock_generated_apis,
) -> None:
    failure = ApiException(status=503, reason="Service Unavailable")
    failure.body = "api unavailable"
    mock_generated_apis["author"].intro_author_get.side_effect = failure
    client = ZbMATHClientV1()

    with pytest.raises(ZbMATHAPIError) as exc_info:
        client.author.info()

    assert exc_info.value.status == 503
    assert exc_info.value.reason == "Service Unavailable"
    assert exc_info.value.body == "api unavailable"


def test_generated_openapi_exception(
    mock_generated_apis,
) -> None:

    # mock OpenApiException as get result error
    mock_generated_apis[
        "author"
    ].intro_author_get.side_effect = OpenApiException(
        "invalid generated response"
    )

    client = ZbMATHClientV1()
    with pytest.raises(ZbMATHClientError):
        client.author.info()


def test_generated_validation_error(
    mock_generated_apis,
):
    # need a concrete pydantic model as validation errors are bound to
    # concrete pydantic models
    class Payload(BaseModel):
        value: int

    with pytest.raises(ValidationError) as exc_info:
        Payload(value="not an int")

    mock_generated_apis["author"].intro_author_get.side_effect = exc_info.value

    client = ZbMATHClientV1()
    with pytest.raises(ZbMATHClientError):
        client.author.info()
