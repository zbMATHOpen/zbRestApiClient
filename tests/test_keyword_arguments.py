"""
Test whether the generated client keyword arguments match the keyword arguments
given in the client.pyi stub file for the resource protocol classes.
"""
import ast
from importlib.resources import files

import pytest

from zbmath_client.client import Resource, ResourceConfig
from zbmath_client.generated import (
    ApiClient,
    Configuration,
    V1AuthorApi,
    V1ClassificationApi,
    V1DocumentApi,
    V1SerialApi,
    V1SoftwareApi,
)


@pytest.fixture
def api_client():
    # only need the api_client to instantiate the resource classes
    # no real connections happen, so we can use a dummy host here
    return ApiClient(Configuration(host=""))


@pytest.fixture
def author_resource(api_client):
    author_api = V1AuthorApi(api_client)

    return Resource(
        ResourceConfig(
            info_method=author_api.intro_author_get,
            get_method=author_api.get_author_by_zbmath_code_author_code_get,
            search_method=author_api.get_author_by_syntax_string_author_search_get,
            structured_search_method=(
                author_api.get_author_by_field_author_structured_search_get
            ),
        )
    )


@pytest.fixture
def classification_resource(api_client):
    classification_api = V1ClassificationApi(api_client)

    return Resource(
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
        )
    )


@pytest.fixture
def document_resource(api_client):
    document_api = V1DocumentApi(api_client)

    return Resource(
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
        )
    )


@pytest.fixture
def serial_resource(api_client):
    serial_api = V1SerialApi(api_client)

    return Resource(
        ResourceConfig(
            info_method=serial_api.intro_serial_get,
            get_method=serial_api.get_serial_by_id_serial_id_get,
            search_method=serial_api.get_serial_by_syntax_string_serial_search_get,
            structured_search_method=(
                serial_api.get_serial_by_field_serial_structured_search_get
            ),
        )
    )


@pytest.fixture
def software_resource(api_client):
    software_api = V1SoftwareApi(api_client)

    return Resource(
        ResourceConfig(
            info_method=software_api.intro_software_get,
            get_method=software_api.get_software_by_id_software_id_get,
            search_method=software_api.get_software_by_syntax_string_software_search_get,
            structured_search_method=(
                software_api.get_software_by_field_software_structured_search_get
            ),
        )
    )


def get_fields_from_pyi_class(
    pyi_content: str,
    class_name: str,
    method_name: str = "structured_search",
) -> set[str]:
    """
    Parses the given pyi stub content and returns the parameters of the
    method with name method_name of the given class.
    """
    tree = ast.parse(pyi_content)

    # find the correct class definition in the AST and the structured search
    # method in this class
    class_found = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            class_found = True
            for subnode in node.body:
                if (
                    isinstance(subnode, ast.FunctionDef)
                    and subnode.name == method_name
                ):
                    kw_only_params = {
                        str(arg.arg) for arg in subnode.args.kwonlyargs
                    }
                    return kw_only_params

    if not class_found:
        raise ValueError(
            f"Class {class_name} not found in the stub file client.pyi."
        )

    # class found but no method with the correct name
    raise ValueError(
        f"No method '{method_name}' for class '{class_name}' "
        f"found in the stub file client.pyi."
    )


@pytest.mark.parametrize(
    "resource_fixture, pyi_class_name",
    [
        ("author_resource", "_AuthorResource"),
        ("classification_resource", "_ClassificationResource"),
        ("document_resource", "_DocumentResource"),
        ("serial_resource", "_SerialResource"),
        ("software_resource", "_SoftwareResource"),
    ]
)
def test_pyi_stubs_match_generated_client(
    request,
    resource_fixture,
    pyi_class_name
):
    # use pytest's built-in request fixture to get the resource instance
    resource_instance = request.getfixturevalue(resource_fixture)
    runtime_allowed_fields = set(resource_instance._allowed_field_names)

    pyi_path = files("zbmath_client") / "client.pyi"
    pyi_content = pyi_path.read_text()

    # get parameters from the pyi stub content using AST parsing
    pyi_parameters = get_fields_from_pyi_class(pyi_content, pyi_class_name)

    # ignore standard parameters which are not part of the structured search
    # fields
    pyi_parameters.discard("page")
    pyi_parameters.discard("results_per_page")
    pyi_parameters.discard("self")

    missing_in_pyi = set(runtime_allowed_fields) - set(pyi_parameters)
    extra_in_pyi = pyi_parameters - runtime_allowed_fields

    assert not missing_in_pyi, (
        f"There are fields missing in client.pyi which the generated client "
        f"supports: {missing_in_pyi}"
    )
    assert not extra_in_pyi, (
        f"client.pyi has fields which the generated client does not support: "
        f"{extra_in_pyi}"
    )


@pytest.mark.parametrize(
    "resource_fixture",
    [
        "author_resource",
        "classification_resource",
        "document_resource",
        "serial_resource",
        "software_resource",
    ]
)
@pytest.mark.parametrize(
    "search_field",
    [
        "mock_search_field",
        "_request_timeout",
        "_headers",
        "_request_auth",
        "_host_index",
        "_content_type",
    ],
)
def test_unknown_search_field(
    request,
    resource_fixture,
    search_field,
):
    resource_instance = request.getfixturevalue(resource_fixture)

    # Unknown fields and private request options are not public search fields.
    with pytest.raises(TypeError, match="unexpected keyword argument"):
        resource_instance.structured_search(**{search_field: "value"})
