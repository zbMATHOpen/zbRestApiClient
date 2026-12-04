# zbmath-client

Small convenience wrapper around a generated Python client for the zbMATH Open REST API.

The generated OpenAPI client lies in `zbmath_client.generated`.
The public entry point for application code is `get_zbmath_client()`.
It selects the client implementation for the requested API version, where the
default is `ZbMATHClientV1`. Currently, only `ZbMATHClientV1` is implemented.
Unsupported API versions raise a `ZbMATHVersionNotImplementedError`.

## Usage

```python
from zbmath_client import get_zbmath_client

Client = get_zbmath_client(version=1)

with Client() as client:
    document = client.document.get("12345")
    documents = client.document.search("au:Noether")
    authors = client.author.structured_search(author_name="Noether")
```

The wrapper is organized by API resource:

- `client.author`
- `client.classification`
- `client.document`
- `client.serial`
- `client.software`

Each resource uses the same runtime implementation and exposes the same basic
operations:

```python
from zbmath_client import get_zbmath_client

Client = get_zbmath_client(version=1)

with Client() as client:
    client.document.info()
    client.document.get("6383667")
    client.document.search("au:Noether", page=0, results_per_page=100)
    client.document.structured_search(author_name="Noether")
```

`info()` returns some basic information about a group of resources.

`get()` returns a single resource by its ID.

`search()` calls the zbMATH syntax search endpoint.

`structured_search()` calls the structured search endpoint. The
resource-specific keyword signatures are defined in a stub file, so IDE
autocomplete and static typo detection remain available without duplicate
runtime implementations. Unknown structured-search keywords raise a `TypeError`
before a request is made.

The value of `results_per_page` can be at most 500, and the total number of
results returned by the API for one query is 10'000.

For multipage searches, use the iterator helpers:

```python
from zbmath_client import get_zbmath_client

Client = get_zbmath_client(version=1)

with Client() as client:
    for document in client.document.iter_search(
        "au:Smith",
        results_per_page=10,
        max_results=20,
    ):
        print(document)

    for document in client.document.iter_structured_search(
        author_name="Smith",
        results_per_page=100,
        max_results=1000,
    ):
        print(document)
```

where `max_results=100` is the default and means that iteration continues until
the last record is yielded, the `max_results` limit is reached, or the maximum
result window of 10'000 is exhausted.
Setting `max_results=None` is equivalent to no limit, which means that
the search continues until all results or the maximum of 10'000 entries are
fetched.

Some example scripts are available in `examples/`.

## Retries

The client has two independent parameters which control retries:

- `retries` configures urllib3's internal transport and HTTP-status retries.
  It accepts an integer or `urllib3.util.Retry`, and defaults to `None`
  (disabled). This parameter is passed to the generated client.
- `request_retries` retries complete resource GET calls after a
  `urllib3.exceptions.ProtocolError`, `http.client.IncompleteRead`, or
  `urllib3.exceptions.ReadTimeoutError`. It accepts a positive integer
  or a `Retry` instance. It defaults to `None` (disabled).

```python
from urllib3.util import Retry

from zbmath_client import ZbMATHClientV1

with ZbMATHClientV1(
    retries=Retry(
        total=3,
        status_forcelist=[429, 500, 502, 503, 504],
        respect_retry_after_header=True,
    ),
    request_retries=Retry(total=2, read=2, backoff_factor=1),
) as client:
    documents = client.document.search("au:Noether")
```

### Why an extra request retry policy?

The generated client requests responses with `preload_content=False` and
reads the body afterward. An incomplete body can therefore raise a
`ProtocolError` wrapping `IncompleteRead` outside urllib3's retry loop. This
means that such `ProtocolError`s are not retried by the generated client.

`request_retries` covers this gap by repeating the entire GET call, rather
than attempting to read the damaged stream again. This applies to `info()`,
`get()`, both search methods, and individual pages fetched by either iterator.
Successful pages are not fetched again, documents are not yielded twice, and
`max_results` retains its existing behavior.

The budgets of the two retries are independent: each new complete call starts a
fresh urllib3 transport budget.

## Rate limiting

By default, a rate limit of one request per second is used which is shared
across all five resources. This default value can be overridden by setting
`requests_per_second` to a positive number. `None` is not allowed.

```python
from zbmath_client import get_zbmath_client

Client = get_zbmath_client(version=1)

# 2 requests per second
with Client(requests_per_second=2.0) as client:
    author = client.author.get("noether.emmy")
    document = client.document.get("6383667")
```

Please keep the number of HTTP requests per second at a reasonable rate.

## Terms and Conditions

The legal terms and conditions of the zbMATH API can be found at
https://static.zbmath.org/legal/api-terms-and-conditions.html.

It is recommended to specify a `User-Agent` header when making requests, which
can be done by passing a `user_agent` parameter to the client constructor. The
default is `zbMATH Open REST Client/{client_version}/python`. For example:

```python
from zbmath_client import get_zbmath_client

Client = get_zbmath_client(version=1)

with Client(user_agent="your-agent-name") as client:
    client.document.get("6383667")
```

where `your-agent-name` is a string that identifies your application.

## Development

The generated client under `src/zbmath_client/generated` is excluded from Ruff
and type checks and should not be edited manually.

To install and run tests, use:

```bash
python -m pip install -e ".[dev,test]"
python -m pytest
python -m ruff check
python -m mypy
```

To run the example scripts:

```bash
python examples/author_examples.py
python examples/classification_examples.py
python examples/document_examples.py
python examples/serial_examples.py
python examples/software_examples.py
```

## Updating the generated client

For updating the generated client, you must have the `openapi-generator-cli`
installed. The installation instructions can be found at
https://openapi-generator.tech/docs/installation.

As the OpenAPI Python generator is not yet able to handle enums with array
values correctly, the script `scripts/adjust_openapi.py` is used to adjust the
openapi specification before creating a new client. In a future version of the
generator, this might not be needed anymore.

If you want to update the client, first replace `openapi/openapi.json` with the
latest specification, and then run:

```bash
./generate-client.sh
```

After running the script, run the tests again and check whether the example
scripts in `examples/` still work. Changes in the RestAPI specification might
require updating the client wrapper `zbmath_client.client`.


## AI Disclosure

This project was developed using AI assistance, in particular for code review
and generating tests. For more information, see the [AI Disclosure](AI_DISCLOSURE.md) file,
which follows the [AI Disclosure Convention](https://github.com/ggfevans/ai-disclosure).

Note: The generated client in `src/zbmath_client/generated` was generated using
the [OpenAPI Python generator](https://openapi-generator.tech/docs/generators/python),
which is based on templates and does not use LLMs.
