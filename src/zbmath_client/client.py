from __future__ import annotations

from dataclasses import dataclass, field
from http.client import IncompleteRead
from importlib.metadata import PackageNotFoundError, version as package_version
import inspect
import logging
from time import sleep
from typing import (
    Any,
    Callable,
    FrozenSet,
    Generic,
    Iterator,
    Mapping,
    Optional,
    Tuple,
    TypeVar,
    Union,
)

from pydantic import ValidationError
from urllib3.exceptions import MaxRetryError, ProtocolError, ReadTimeoutError
from urllib3.util import Retry

from zbmath_client.exceptions import ZbMATHAPIError, ZbMATHClientError
from zbmath_client.generated import (
    ApiClient,
    ApiException,
    Configuration,
    OpenApiException,
    V1AuthorApi,
    V1ClassificationApi,
    V1DocumentApi,
    V1SerialApi,
    V1SoftwareApi,
)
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
from zbmath_client.limiter import TokenBucketLimiter

DEFAULT_HOST = "https://api.zbmath.org/v1/"
DEFAULT_RESULTS_PER_PAGE = 100
DEFAULT_MAX_RESULTS = 100
PACKAGE_NAME = "zbmath-client"
logger = logging.getLogger(__name__)


RequestTimeout = Optional[Union[float, Tuple[float, float]]]
AuthorRecord = ZbmathdatamodelsDisplayAuthorAuthor

GetResponseT = TypeVar("GetResponseT", covariant=True)
SearchResponseT = TypeVar("SearchResponseT", covariant=True)
ItemT = TypeVar("ItemT", covariant=True)
CallReturnT = TypeVar("CallReturnT", covariant=True)


@dataclass(frozen=True)
class ResourceConfig(Generic[GetResponseT, SearchResponseT]):
    info_method: Callable[..., object]
    get_method: Callable[..., GetResponseT]
    search_method: Callable[..., SearchResponseT]
    structured_search_method: Callable[..., SearchResponseT]
    field_aliases: Mapping[str, str] = field(default_factory=dict)


class Resource(Generic[GetResponseT, SearchResponseT, ItemT]):
    """
    Shared implementation for all zbMATH API resources.

    The concrete resource classes are defined in client.pyi.
    """

    def __init__(
        self,
        config: ResourceConfig[GetResponseT, SearchResponseT],
        request_timeout: RequestTimeout = None,
        *,
        rate_limiter: Optional[Callable[[], None]] = None,
        request_retries: Optional[Union[int, Retry]] = None,
    ) -> None:
        self._config = config
        self._request_timeout = request_timeout
        self._rate_limiter = rate_limiter
        self._request_retries = (
            None
            if request_retries is None
            else Retry.from_int(request_retries)
        )
        self._allowed_field_names = self._structured_search_field_names()

    def info(self) -> object:
        return self._call(self._config.info_method)

    def get(self, id_or_code: str) -> GetResponseT:
        return self._call(self._config.get_method, id_or_code)

    def search(
        self,
        query: str,
        *,
        page: int = 0,
        results_per_page: int = DEFAULT_RESULTS_PER_PAGE,
    ) -> SearchResponseT:
        return self._call(
            self._config.search_method,
            query,
            page=page,
            results_per_page=results_per_page,
        )

    def iter_search(
        self,
        query: str,
        *,
        results_per_page: int = DEFAULT_RESULTS_PER_PAGE,
        max_results: Optional[int] = DEFAULT_MAX_RESULTS,
    ) -> Iterator[ItemT]:
        yield from self._iter_pages(
            lambda page: self.search(
                query,
                page=page,
                results_per_page=results_per_page,
            ),
            max_results=max_results,
        )

    def structured_search(
        self,
        *,
        page: int = 0,
        results_per_page: int = DEFAULT_RESULTS_PER_PAGE,
        **fields: Any,
    ) -> SearchResponseT:
        return self._call(
            self._config.structured_search_method,
            page=page,
            results_per_page=results_per_page,
            **self._get_generated_fields(fields),
        )

    def iter_structured_search(
        self,
        *,
        results_per_page: int = DEFAULT_RESULTS_PER_PAGE,
        max_results: Optional[int] = DEFAULT_MAX_RESULTS,
        **fields: Any,
    ) -> Iterator[ItemT]:
        yield from self._iter_pages(
            lambda page: self.structured_search(
                page=page,
                results_per_page=results_per_page,
                **fields,
            ),
            max_results=max_results,
        )

    def _get_generated_fields(
        self,
        fields: Mapping[str, Any],
    ) -> dict[str, Any]:
        """
        Convert input fields to a dict compatible to kwargs for the generated
        client methods. Check if some unknown fields are used and raise a
        TypeError in this case.
        """
        if self._allowed_field_names is not None:
            unknown_fields = set(fields) - self._allowed_field_names
            if unknown_fields:
                field_name = sorted(unknown_fields)[0]
                msg = (
                    "structured_search() got an unexpected keyword argument "
                    f"{field_name!r}"
                )
                raise TypeError(msg)

        provided_fields = {
            name: value for name, value in fields.items() if value is not None
        }
        return {
            self._config.field_aliases.get(name, name): value
            for name, value in provided_fields.items()
        }

    def _structured_search_field_names(self) -> Optional[FrozenSet[str]]:
        """
        Get all allowed structured search field names for the
        structured_search_method given in self._config, except of
        "page" and "results_per_page" which are handled individually,
        and private request options whose names start with "_".
        """
        parameters = inspect.signature(
            self._config.structured_search_method
        ).parameters.values()

        field_names = {
            parameter.name
            for parameter in parameters
            if parameter.kind
               not in {
                   inspect.Parameter.VAR_KEYWORD,
                   inspect.Parameter.VAR_POSITIONAL,
               }
               and parameter.name not in {"page", "results_per_page"}
               and not parameter.name.startswith("_")
        }

        if not field_names:
            return None

        generated_to_public = {
            generated_name: public_name
            for public_name, generated_name
            in self._config.field_aliases.items()
        }

        public_names = {
            generated_to_public.get(field_name, field_name)
            for field_name in field_names
        }
        return frozenset(public_names)

    def _call(
        self,
        method: Callable[..., CallReturnT],
        *args: Any,
        **kwargs: Any,
    ) -> CallReturnT:
        if self._request_timeout is not None:
            # the generated client uses _request_timeout for all API calls
            kwargs.setdefault("_request_timeout", self._request_timeout)

        policy = self._request_retries
        retry_number = 0
        while True:
            if self._rate_limiter is not None:
                self._rate_limiter()

            try:
                return method(*args, **kwargs)
            except (ProtocolError, IncompleteRead, ReadTimeoutError) as exc:
                # need this to catch urllib3 ProtocolError, IncompleteRead,
                # and ReadTimeoutError which sometimes happen if the zbmath
                # API server is overloaded.
                if policy is None:
                    raise

                # convert IncompleteRead to a ProtocolError, urllib3 otherwise
                # classifies a direct IncompleteRead as "other", which would
                # bypass the configured read budget.
                error = (
                    ProtocolError("Incomplete response body", exc)
                    if isinstance(exc, IncompleteRead) else exc
                )

                try:
                    policy = policy.increment(method="GET", error=error)
                except MaxRetryError:
                    raise exc from exc.__cause__

                retry_number += 1
                backoff = policy.get_backoff_time()
                logger.warning(
                    "Retrying %s after %s: retry=%d backoff=%.3fs",
                    getattr(method, "__name__", type(method).__name__),
                    type(exc).__name__, retry_number, backoff,
                )
                if backoff > 0:
                    sleep(backoff)

            except ApiException as exc:
                raise ZbMATHAPIError.from_exception(exc) from exc

            except (OpenApiException, ValidationError) as exc:
                raise ZbMATHClientError(str(exc)) from exc

    def _iter_pages(
        self,
        fetch_page: Callable[[int], SearchResponseT],
        *,
        max_results: Optional[int],
    ) -> Iterator[ItemT]:
        if max_results is not None and max_results < 0:
            msg = "max_results must be greater than or equal to 0"
            raise ZbMATHClientError(msg)

        if max_results == 0:
            return

        yielded = 0
        page = 0
        while True:
            try:
                response = fetch_page(page)
            except ZbMATHAPIError as e:
                if e.max_result_window_exception():
                    # max result window reached return and raise no exception
                    logger.warning("Maximum result window reached.")
                    return

                # re-raise other exceptions
                raise

            items = list(getattr(response, "result", None) or [])
            if not items:
                return

            for item in items:
                if max_results is not None and yielded >= max_results:
                    return
                yield item
                yielded += 1

            status = getattr(response, "status", None)
            total = getattr(status, "nr_total_results", None)

            # check if all results have been returned
            if ((total is not None and yielded >= total) or
                (max_results is not None and yielded >= max_results)):
                return

            page += 1


class ZbMATHClientV1:
    """Convenience wrapper around the generated zbMATH OpenAPI client."""

    def __init__(
        self,
        *,
        host: str = DEFAULT_HOST,
        timeout: RequestTimeout = None,
        user_agent: Optional[str] = None,
        retries: Any = None,
        request_retries: Optional[Union[int, Retry]] = None,
        requests_per_second: float = 1.0,
    ) -> None:
        """
        A wrapper around the generated zbMATH OpenAPI client.

        :param host: The host to use for the API.
        :param timeout: A timeout for API requests.
        :param user_agent: User agent which is sent in the request header.
        :param retries: Integer or urllib3 Retry policy for internal transport
        and HTTP-status retries. None keeps urllib3 defaults; False or 0
        disables them. Retry-After is respected according to this policy.
        :param request_retries: Separate integer or urllib3 Retry policy for
        complete GET calls failing with ProtocolError, IncompleteRead, or
        ReadTimeoutError, including deferred response-body reads.
        Disabled by default (None).
        Does not retry HTTP exceptions or exhausted urllib3 MaxRetryError.
        Budgets can multiply: each new call has a fresh transport budget.
        :param requests_per_second: Positive, finite rate shared by all
        resources. Defaults to 1.0; None is not allowed. The token bucket
        has a fixed capacity of one, so idle time cannot accumulate bursts.
        """
        self.configuration = Configuration(host=host)
        self.configuration.retries = retries
        self.api_client = ApiClient(self.configuration)

        if user_agent is None:
            try:
                client_version = package_version(PACKAGE_NAME)
                self.api_client.user_agent = (
                    f"zbMATH Open REST Client/{client_version}/python"
                )
            except PackageNotFoundError:
                # use the default user agent of the generated client
                # if package metadata is not available
                pass
        else:
            self.api_client.user_agent = user_agent

        rate_limiter = TokenBucketLimiter(requests_per_second).wait

        author_api = V1AuthorApi(self.api_client)
        self.author: Resource[
            ZbmathdatamodelsDisplayAuthorResultID,
            ZbmathdatamodelsDisplayAuthorResultSearch,
            AuthorRecord,
        ] = Resource(
            ResourceConfig(
                info_method=author_api.intro_author_get,
                get_method=author_api.get_author_by_zbmath_code_author_code_get,
                search_method=author_api.get_author_by_syntax_string_author_search_get,
                structured_search_method=(
                    author_api.get_author_by_field_author_structured_search_get
                ),
            ),
            request_timeout=timeout,
            rate_limiter=rate_limiter,
            request_retries=request_retries,
        )

        classification_api = V1ClassificationApi(self.api_client)
        self.classification: Resource[
            ZbmathdatamodelsDisplayClassificationResultID,
            ZbmathdatamodelsDisplayClassificationResultSearch,
            Classification,
        ] = Resource(
            ResourceConfig(
                info_method=classification_api.intro_classification_get,
                get_method=(
                    classification_api
                    .get_classification_by_msc2020_code_classification_code_get
                ),
                search_method=(
                    classification_api
                    .get_msc2020_by_syntax_string_classification_search_get
                ),
                structured_search_method=(
                    classification_api
                    .get_msc2020_by_field_classification_structured_search_get
                ),
            ),
            request_timeout=timeout,
            rate_limiter=rate_limiter,
            request_retries=request_retries,
        )

        document_api = V1DocumentApi(self.api_client)
        self.document: Resource[
            ZbmathdatamodelsDisplayDocumentResultID,
            ZbmathdatamodelsDisplayDocumentResultSearch,
            Document,
        ] = Resource(
            ResourceConfig(
                info_method=document_api.intro_document_get,
                get_method=document_api.get_document_by_zbmath_id_document_id_get,
                search_method=(
                    document_api.get_document_by_syntax_string_document_search_get
                ),
                structured_search_method=(
                    document_api.get_document_by_field_document_structured_search_get
                ),
                field_aliases={
                    "arxiv_id": "ar_xiv_id",
                    "zbmath_id": "zb_math_open_document_id",
                },
            ),
            request_timeout=timeout,
            rate_limiter=rate_limiter,
            request_retries=request_retries,
        )

        serial_api = V1SerialApi(self.api_client)
        self.serial: Resource[
            ZbmathdatamodelsDisplaySerialResultID,
            ZbmathdatamodelsDisplaySerialResultSearch,
            Serial,
        ] = Resource(
            ResourceConfig(
                info_method=serial_api.intro_serial_get,
                get_method=serial_api.get_serial_by_id_serial_id_get,
                search_method=serial_api.get_serial_by_syntax_string_serial_search_get,
                structured_search_method=(
                    serial_api.get_serial_by_field_serial_structured_search_get
                ),
            ),
            request_timeout=timeout,
            rate_limiter=rate_limiter,
            request_retries=request_retries,
        )

        software_api = V1SoftwareApi(self.api_client)
        self.software: Resource[
            ZbmathdatamodelsDisplaySoftwareResultID,
            ZbmathdatamodelsDisplaySoftwareResultSearch,
            Software,
        ] = Resource(
            ResourceConfig(
                info_method=software_api.intro_software_get,
                get_method=software_api.get_software_by_id_software_id_get,
                search_method=software_api.get_software_by_syntax_string_software_search_get,
                structured_search_method=(
                    software_api.get_software_by_field_software_structured_search_get
                ),
            ),
            request_timeout=timeout,
            rate_limiter=rate_limiter,
            request_retries=request_retries,
        )

    def close(self) -> None:
        self.api_client.rest_client.pool_manager.clear()

    def __enter__(self) -> "ZbMATHClientV1":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
