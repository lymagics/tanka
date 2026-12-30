import asyncio

from hamcrest import assert_that, calling, equal_to, is_, raises

from fakes import Fixed
from tanka.abort import Abort
from tanka.body import Empty, Text
from tanka.headers import Headers
from tanka.method import Delete, Get, Post
from tanka.request import Request
from tanka.response import Response
from tanka.routes import Mount, Route, Routes


async def test_dispatches_to_first_matching_route():
    assert_that(
        (
            await Routes(
                Route(Get(), "/a", Fixed(Response(201, Text("first")))),
                Route(Get(), "/a", Fixed(Response(202, Text("second")))),
            ).response(Request(Get(), "/a", Headers(), Empty()))
        ).status(),
        equal_to(201),
        "Routes must pick the first matching route",
    )


async def test_skips_routes_that_do_not_match():
    assert_that(
        (
            await Routes(
                Route(Post(), "/b", Fixed(Response(200, Text("post")))),
                Route(Get(), "/b", Fixed(Response(203, Text("get")))),
            ).response(Request(Get(), "/b", Headers(), Empty()))
        ).status(),
        equal_to(203),
        "Routes must skip routes whose method differs",
    )


def test_aborts_with_not_found_when_nothing_matches():
    assert_that(
        calling(asyncio.run).with_args(
            Routes(Route(Get(), "/", Fixed(Response(Text(""))))).response(
                Request(Get(), "/missing", Headers(), Empty())
            )
        ),
        raises(Exception, "No route matches GET /missing"),
        "Routes must abort with 404 when no route matches",
    )


def test_matches_when_any_route_matches():
    assert_that(
        Routes(
            Route(Get(), "/x", Fixed(Response(Text("")))),
            Route(Get(), "/y", Fixed(Response(Text("")))),
        ).matches(Request(Get(), "/y", Headers(), Empty())),
        is_(True),
        "Routes must match when any nested route matches",
    )


def test_does_not_match_when_empty():
    assert_that(
        Routes().matches(Request(Get(), "/", Headers(), Empty())),
        is_(False),
        "Empty Routes must match nothing",
    )


async def test_aborts_with_method_not_allowed_when_path_matches():
    try:
        await Routes(
            Route(Get(), "/users", Fixed(Response(Text("list")))),
            Route(Post(), "/users", Fixed(Response(Text("create")))),
        ).response(Request(Delete(), "/users", Headers(), Empty()))
    except Abort as error:
        assert_that(
            (error.status(), error.headers().header("allow")),
            equal_to((405, "GET, POST")),
            "Routes must abort with 405 and Allow header for wrong method",
        )
    else:
        raise AssertionError("Expected Abort(405)")


async def test_deduplicates_allowed_methods_for_method_not_allowed():
    try:
        await Routes(
            Route(Get(), "/users", Fixed(Response(Text("first")))),
            Route(Get(), "/users", Fixed(Response(Text("second")))),
            Route(Post(), "/users", Fixed(Response(Text("create")))),
        ).response(Request(Delete(), "/users", Headers(), Empty()))
    except Abort as error:
        assert_that(
            error.headers().header("allow"),
            equal_to("GET, POST"),
            "Allow header must list each supported method once",
        )
    else:
        raise AssertionError("Expected Abort(405)")


async def test_method_not_allowed_through_nested_routes_and_mount():
    routes = Routes(
        Mount(
            "/api",
            Routes(Route(Get(), "/users", Fixed(Response(Text("list"))))),
        ),
        Routes(Route(Post(), "/items", Fixed(Response(Text("create"))))),
    )
    try:
        await routes.response(
            Request(Delete(), "/api/users", Headers(), Empty())
        )
    except Abort as error:
        assert_that(
            (error.status(), error.headers().header("allow")),
            equal_to((405, "GET")),
            "Mount must propagate 405 with Allow header for wrong method",
        )
    else:
        raise AssertionError("Expected Abort(405)")

    try:
        await routes.response(Request(Delete(), "/items", Headers(), Empty()))
    except Abort as error:
        assert_that(
            (error.status(), error.headers().header("allow")),
            equal_to((405, "POST")),
            "Nested Routes must propagate 405 with Allow header",
        )
    else:
        raise AssertionError("Expected Abort(405)")
