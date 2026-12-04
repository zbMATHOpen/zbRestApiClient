from typing import (
    Any,
    Callable,
    FrozenSet,
    Generic,
    Iterator,
    Mapping,
    Optional,
    Protocol,
    Tuple,
    TypeVar,
    Union,
)

from urllib3.util import Retry

from zbmath_client.generated.api_client import ApiClient
from zbmath_client.generated.configuration import Configuration
from zbmath_client.generated.models import (
    Classification,
    Document,
    Serial,
    Software,
    ZbmathdatamodelsDisplayAuthorAuthor,
    ZbmathdatamodelsDisplayAuthorResultID,
    ZbmathdatamodelsDisplayAuthorResultSearch,
    ZbmathdatamodelsDisplayClassificationResultID,
    ZbmathdatamodelsDisplayClassificationResultSearch,
    ZbmathdatamodelsDisplayDocumentResultID,
    ZbmathdatamodelsDisplayDocumentResultSearch,
    ZbmathdatamodelsDisplaySerialResultID,
    ZbmathdatamodelsDisplaySerialResultSearch,
    ZbmathdatamodelsDisplaySoftwareResultID,
    ZbmathdatamodelsDisplaySoftwareResultSearch,
)

DEFAULT_HOST: str
DEFAULT_RESULTS_PER_PAGE: int
DEFAULT_MAX_RESULTS: int

RequestTimeout = Optional[Union[float, Tuple[float, float]]]
AuthorRecord = ZbmathdatamodelsDisplayAuthorAuthor

GetResponseT = TypeVar("GetResponseT", covariant=True)
SearchResponseT = TypeVar("SearchResponseT", covariant=True)
ItemT = TypeVar("ItemT", covariant=True)
CallReturnT = TypeVar("CallReturnT", covariant=True)
ResourceConfigGetResponseT = TypeVar("ResourceConfigGetResponseT")
ResourceConfigSearchResponseT = TypeVar("ResourceConfigSearchResponseT")
ResourceGetResponseT = TypeVar("ResourceGetResponseT")
ResourceSearchResponseT = TypeVar("ResourceSearchResponseT")
ResourceItemT = TypeVar("ResourceItemT")


class ResourceConfig(
    Generic[ResourceConfigGetResponseT, ResourceConfigSearchResponseT]
):
    info_method: Callable[..., object]
    get_method: Callable[..., ResourceConfigGetResponseT]
    search_method: Callable[..., ResourceConfigSearchResponseT]
    structured_search_method: Callable[..., ResourceConfigSearchResponseT]
    field_aliases: Mapping[str, str]

    def __init__(
        self,
        info_method: Callable[..., object],
        get_method: Callable[..., ResourceConfigGetResponseT],
        search_method: Callable[..., ResourceConfigSearchResponseT],
        structured_search_method: Callable[..., ResourceConfigSearchResponseT],
        field_aliases: Mapping[str, str] = ...,
    ) -> None:
        ...


class Resource(
    Generic[ResourceGetResponseT, ResourceSearchResponseT, ResourceItemT]
):
    _config: ResourceConfig[ResourceGetResponseT, ResourceSearchResponseT]
    _request_timeout: RequestTimeout
    _rate_limiter: Optional[Callable[[], None]]
    _request_retries: Optional[Retry]
    _allowed_field_names: Optional[FrozenSet[str]]

    def __init__(
        self,
        config: ResourceConfig[ResourceGetResponseT, ResourceSearchResponseT],
        request_timeout: RequestTimeout = ...,
        *,
        rate_limiter: Optional[Callable[[], None]] = ...,
        request_retries: Optional[Union[int, Retry]] = ...,
    ) -> None:
        ...

    def info(self) -> object:
        ...

    def get(self, id_or_code: str) -> ResourceGetResponseT:
        ...

    def search(
        self,
        query: str,
        *,
        page: int = ...,
        results_per_page: int = ...,
    ) -> ResourceSearchResponseT:
        ...

    def iter_search(
        self,
        query: str,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
    ) -> Iterator[ResourceItemT]:
        ...

    def structured_search(
        self,
        *,
        page: int = ...,
        results_per_page: int = ...,
        **fields: Any,
    ) -> ResourceSearchResponseT:
        ...

    def iter_structured_search(
        self,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
        **fields: Any,
    ) -> Iterator[ResourceItemT]:
        ...

    def _call(
        self,
        method: Callable[..., CallReturnT],
        *args: Any,
        **kwargs: Any,
    ) -> CallReturnT:
        ...

    def _get_generated_fields(
        self,
        fields: Mapping[str, Any]
    ) -> dict[str, Any]:
        ...

    def _iter_pages(
        self,
        fetch_page: Callable[[int], SearchResponseT],
        *,
        max_results: Optional[int],
    ) -> Iterator[ResourceItemT]:
        ...

    def _structured_search_field_names(self) -> Optional[FrozenSet[str]]:
        ...


class _CommonResource(Protocol[GetResponseT, SearchResponseT, ItemT]):
    def info(self) -> object:
        ...

    def get(self, id_or_code: str) -> GetResponseT:
        ...

    def search(
        self,
        query: str,
        *,
        page: int = ...,
        results_per_page: int = ...,
    ) -> SearchResponseT:
        ...

    def iter_search(
        self,
        query: str,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
    ) -> Iterator[ItemT]:
        ...


class _AuthorResource(
    _CommonResource[
        ZbmathdatamodelsDisplayAuthorResultID,
        ZbmathdatamodelsDisplayAuthorResultSearch,
        AuthorRecord,
    ],
    Protocol,
):
    def structured_search(
        self,
        *,
        page: int = ...,
        results_per_page: int = ...,
        anywhere: Optional[str] = ...,
        author_code: Optional[str] = ...,
        author_name: Optional[str] = ...,
        award: Optional[str] = ...,
        collective_code: Optional[str] = ...,
        external_id: Optional[str] = ...,
        family_name: Optional[str] = ...,
        given_name: Optional[str] = ...,
        main_fields: Optional[str] = ...,
        reviewer_id: Optional[str] = ...,
        state: Optional[str] = ...,
        year: Optional[str] = ...,
    ) -> ZbmathdatamodelsDisplayAuthorResultSearch:
        ...

    def iter_structured_search(
        self,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
        anywhere: Optional[str] = ...,
        author_code: Optional[str] = ...,
        author_name: Optional[str] = ...,
        award: Optional[str] = ...,
        collective_code: Optional[str] = ...,
        external_id: Optional[str] = ...,
        family_name: Optional[str] = ...,
        given_name: Optional[str] = ...,
        main_fields: Optional[str] = ...,
        reviewer_id: Optional[str] = ...,
        state: Optional[str] = ...,
        year: Optional[str] = ...,
    ) -> Iterator[AuthorRecord]:
        ...


class _ClassificationResource(
    _CommonResource[
        ZbmathdatamodelsDisplayClassificationResultID,
        ZbmathdatamodelsDisplayClassificationResultSearch,
        Classification,
    ],
    Protocol,
):
    def structured_search(
        self,
        *,
        page: int = ...,
        results_per_page: int = ...,
        anywhere: Optional[str] = ...,
        description: Optional[str] = ...,
        level: Optional[str] = ...,
        msc_code: Optional[str] = ...,
    ) -> ZbmathdatamodelsDisplayClassificationResultSearch:
        ...

    def iter_structured_search(
        self,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
        anywhere: Optional[str] = ...,
        description: Optional[str] = ...,
        level: Optional[str] = ...,
        msc_code: Optional[str] = ...,
    ) -> Iterator[Classification]:
        ...


class _DocumentResource(
    _CommonResource[
        ZbmathdatamodelsDisplayDocumentResultID,
        ZbmathdatamodelsDisplayDocumentResultSearch,
        Document,
    ],
    Protocol,
):
    def structured_search(
        self,
        *,
        page: int = ...,
        results_per_page: int = ...,
        anywhere: Optional[str] = ...,
        arxiv_id: Optional[str] = ...,
        author_count: Optional[str] = ...,
        author_name: Optional[str] = ...,
        biographic_reference: Optional[str] = ...,
        database: Optional[str] = ...,
        document_cited_in_summary_review: Optional[str] = ...,
        document_type: Optional[str] = ...,
        doi: Optional[str] = ...,
        editor_name: Optional[str] = ...,
        external_id: Optional[str] = ...,
        keyword: Optional[str] = ...,
        language: Optional[str] = ...,
        msc: Optional[str] = ...,
        publisher: Optional[str] = ...,
        reference_text: Optional[str] = ...,
        review_text: Optional[str] = ...,
        reviewer_id: Optional[str] = ...,
        reviewer_name: Optional[str] = ...,
        reviewing_state: Optional[str] = ...,
        serial_id: Optional[str] = ...,
        software_id: Optional[str] = ...,
        software_name: Optional[str] = ...,
        source: Optional[str] = ...,
        state: Optional[str] = ...,
        title: Optional[str] = ...,
        url: Optional[str] = ...,
        year: Optional[str] = ...,
        zbmath_id: Optional[str] = ...,
    ) -> ZbmathdatamodelsDisplayDocumentResultSearch:
        ...

    def iter_structured_search(
        self,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
        anywhere: Optional[str] = ...,
        arxiv_id: Optional[str] = ...,
        author_count: Optional[str] = ...,
        author_name: Optional[str] = ...,
        biographic_reference: Optional[str] = ...,
        database: Optional[str] = ...,
        document_cited_in_summary_review: Optional[str] = ...,
        document_type: Optional[str] = ...,
        doi: Optional[str] = ...,
        editor_name: Optional[str] = ...,
        external_id: Optional[str] = ...,
        keyword: Optional[str] = ...,
        language: Optional[str] = ...,
        msc: Optional[str] = ...,
        publisher: Optional[str] = ...,
        reference_text: Optional[str] = ...,
        review_text: Optional[str] = ...,
        reviewer_id: Optional[str] = ...,
        reviewer_name: Optional[str] = ...,
        reviewing_state: Optional[str] = ...,
        serial_id: Optional[str] = ...,
        software_id: Optional[str] = ...,
        software_name: Optional[str] = ...,
        source: Optional[str] = ...,
        state: Optional[str] = ...,
        title: Optional[str] = ...,
        url: Optional[str] = ...,
        year: Optional[str] = ...,
        zbmath_id: Optional[str] = ...,
    ) -> Iterator[Document]:
        ...


class _SerialResource(
    _CommonResource[
        ZbmathdatamodelsDisplaySerialResultID,
        ZbmathdatamodelsDisplaySerialResultSearch,
        Serial,
    ],
    Protocol,
):
    def structured_search(
        self,
        *,
        page: int = ...,
        results_per_page: int = ...,
        anywhere: Optional[str] = ...,
        country: Optional[str] = ...,
        issn: Optional[str] = ...,
        language: Optional[str] = ...,
        main_fields: Optional[str] = ...,
        publisher: Optional[str] = ...,
        serial_id: Optional[str] = ...,
        serial_type: Optional[str] = ...,
        state: Optional[str] = ...,
        title: Optional[str] = ...,
        url: Optional[str] = ...,
        year: Optional[str] = ...,
    ) -> ZbmathdatamodelsDisplaySerialResultSearch:
        ...

    def iter_structured_search(
        self,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
        anywhere: Optional[str] = ...,
        country: Optional[str] = ...,
        issn: Optional[str] = ...,
        language: Optional[str] = ...,
        main_fields: Optional[str] = ...,
        publisher: Optional[str] = ...,
        serial_id: Optional[str] = ...,
        serial_type: Optional[str] = ...,
        state: Optional[str] = ...,
        title: Optional[str] = ...,
        url: Optional[str] = ...,
        year: Optional[str] = ...,
    ) -> Iterator[Serial]:
        ...


class _SoftwareResource(
    _CommonResource[
        ZbmathdatamodelsDisplaySoftwareResultID,
        ZbmathdatamodelsDisplaySoftwareResultSearch,
        Software,
    ],
    Protocol,
):
    def structured_search(
        self,
        *,
        page: int = ...,
        results_per_page: int = ...,
        anywhere: Optional[str] = ...,
        author_name: Optional[str] = ...,
        description: Optional[str] = ...,
        keyword: Optional[str] = ...,
        main_fields: Optional[str] = ...,
        programming_language: Optional[str] = ...,
        software_name: Optional[str] = ...,
        sw_math_id: Optional[str] = ...,
    ) -> ZbmathdatamodelsDisplaySoftwareResultSearch:
        ...

    def iter_structured_search(
        self,
        *,
        results_per_page: int = ...,
        max_results: Optional[int] = ...,
        anywhere: Optional[str] = ...,
        author_name: Optional[str] = ...,
        description: Optional[str] = ...,
        keyword: Optional[str] = ...,
        main_fields: Optional[str] = ...,
        programming_language: Optional[str] = ...,
        software_name: Optional[str] = ...,
        sw_math_id: Optional[str] = ...,
    ) -> Iterator[Software]:
        ...


class ZbMATHClientV1:
    configuration: Configuration
    api_client: ApiClient
    author: _AuthorResource
    classification: _ClassificationResource
    document: _DocumentResource
    serial: _SerialResource
    software: _SoftwareResource

    def __init__(
        self,
        *,
        host: str = ...,
        timeout: RequestTimeout = ...,
        user_agent: Optional[str] = ...,
        retries: Any = ...,
        request_retries: Optional[Union[int, Retry]] = ...,
        requests_per_second: float = ...,
    ) -> None:
        ...

    def close(self) -> None:
        ...

    def __enter__(self) -> ZbMATHClientV1:
        ...

    def __exit__(self, *exc_info: object) -> None:
        ...
