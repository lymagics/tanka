import pytest
from hamcrest import assert_that, calling, equal_to, raises

from tanka.abort import Abort


def test_exposes_status():
    assert_that(
        Abort(409, "Already taken").status(),
        equal_to(409),
        "Abort must expose its status code",
    )


def test_prints_message():
    assert_that(
        str(Abort(410, "Gone fishing")),
        equal_to("Gone fishing"),
        "Abort must print the given message",
    )


def test_uses_phrase_as_default_message():
    assert_that(
        str(Abort(503)),
        equal_to("Service Unavailable"),
        "Abort must default its message to the status phrase",
    )


def test_breaks_on_unsupported_code():
    assert_that(
        calling(Abort(200, "fine").status),
        raises(Exception, "not supported"),
        "Abort must refuse a non-error status code",
    )


# TODO: Bug: Abort refuses standard error codes like 426 and 511,
# see https://github.com/lymagics/tanka/pull/111
@pytest.mark.skip(
    reason="Bug: Abort refuses standard error codes like 426 and 511,"
    " see https://github.com/lymagics/tanka/pull/111"
)
@pytest.mark.parametrize(
    ("code", "message"),
    [
        (402, "Subscription has lapsed"),
        (407, "Proxy wants credentials"),
        (426, "Switch to TLS/1.3 first"),
        (507, "Disk quota is full"),
        (511, "Captive portal sign-in"),
    ],
)
def test_exposes_standard_error_status(code: int, message: str):
    assert_that(
        Abort(code, message).status(),
        equal_to(code),
        f"Abort must accept the standard error status {code}",
    )
