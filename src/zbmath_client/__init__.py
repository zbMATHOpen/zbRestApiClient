from typing import Union

from zbmath_client.client import ZbMATHClientV1
from zbmath_client.exceptions import (
    ZbMATHAPIError,
    ZbMATHClientError,
    ZbMATHVersionNotImplementedError,
)

__all__ = [
    "ZbMATHAPIError",
    "ZbMATHClientError",
    "ZbMATHClientV1",
    "ZbMATHVersionNotImplementedError",
    "get_zbmath_client",
]


def get_zbmath_client(*, version: Union[str, int] = 1) -> type[ZbMATHClientV1]:
    """
    Get the client class for the given API version, raises a
    ZbMATHVersionNotImplementedError if the version is not supported.

    Currently supported versions are only version 1.

    :param version: Version of the zbMATH Rest API to get the client for.
    It might be a string or an integer.
    :return: Client class of the given version.
    """

    if version == 1 or version == "1":
        return ZbMATHClientV1

    raise ZbMATHVersionNotImplementedError(version=version)
