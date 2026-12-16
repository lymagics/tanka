import pytest
from hamcrest import assert_that, calling, equal_to, raises

from tanka.abort import Status


def test_names_teapot():
    assert_that(
        Status(418).phrase(),
        equal_to("I'm a Teapot"),
        "Status must give the standard phrase",
    )


@pytest.mark.parametrize("code", [402, 425, 451, 507])
def test_returns_supported_code(code):
    assert_that(
        Status(code).code(),
        equal_to(code),
        "Status must return a supported code unchanged",
    )


@pytest.mark.parametrize("code", [200, 302, 499, 599, 600, 999])
def test_rejects_unsupported_code(code):
    assert_that(
        calling(Status(code).code),
        raises(Exception, "not supported"),
        "Status must reject codes outside the supported table",
    )
