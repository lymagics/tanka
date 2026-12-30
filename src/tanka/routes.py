from abc import abstractmethod

from parse import parse

from tanka.abort import Abort
from tanka.endpoint import Endpoint
from tanka.headers import Headers
from tanka.method import Method
from tanka.request import Request
from tanka.response import Reply
from tanka.target import Path, Target


class Rule(Endpoint):
    @abstractmethod
    def matches(self, request: Request) -> bool:
        pass

    def method_names(self, request: Request) -> tuple[str, ...]:
        return ()


class Route(Rule):
    def __init__(self, method: Method, pattern: str, endpoint: Endpoint):
        self.method = method
        self.pattern = pattern
        self.endpoint = endpoint

    def matches(self, request: Request) -> bool:
        allowed = set(self.method.names()) & set(request.method().names())
        return bool(allowed) and self._parsed(request) is not None

    def method_names(self, request: Request) -> tuple[str, ...]:
        return (
            tuple(self.method.names())
            if self._parsed(request) is not None
            else ()
        )

    async def response(self, request: Request) -> Reply:
        return await self.endpoint.response(
            Request(
                request.method(),
                Target(
                    Path(str(request.target().path()), self.pattern),
                    request.target().query(),
                ),
                request.headers(),
                request.body(),
                request.identity(),
            )
        )

    def _parsed(self, request: Request) -> object:
        path = str(request.target().path())
        return (
            parse(self.pattern, path, case_sensitive=True)
            if path.count("/") == self.pattern.count("/")
            else None
        )


class Routes(Rule):
    def __init__(self, *rules: Rule):
        self.rules = rules

    def matches(self, request: Request) -> bool:
        return any(rule.matches(request) for rule in self.rules)

    def method_names(self, request: Request) -> tuple[str, ...]:
        return tuple(
            dict.fromkeys(
                name
                for rule in self.rules
                for name in rule.method_names(request)
            )
        )

    async def response(self, request: Request) -> Reply:
        for rule in self.rules:
            if rule.matches(request):
                return await rule.response(request)
        methods = self.method_names(request)
        if methods:
            raise Abort(
                405,
                "Method not allowed for "
                f"{' '.join(request.method().names())} {request.target()}",
                Headers({"allow": ", ".join(methods)}),
            )
        raise Abort(
            404,
            "No route matches "
            f"{' '.join(request.method().names())} {request.target()}",
        )


class Mount(Rule):
    def __init__(self, prefix: str, endpoint: Endpoint):
        self.prefix = prefix
        self.endpoint = endpoint

    def matches(self, request: Request) -> bool:
        path = str(request.target().path())
        prefix = self.prefix.rstrip("/")
        return path == (prefix or self.prefix) or path.startswith(f"{prefix}/")

    def method_names(self, request: Request) -> tuple[str, ...]:
        return (
            self.endpoint.method_names(self._stripped(request))
            if self.matches(request) and isinstance(self.endpoint, Rule)
            else ()
        )

    async def response(self, request: Request) -> Reply:
        return await self.endpoint.response(self._stripped(request))

    def _stripped(self, request: Request) -> Request:
        return Request(
            request.method(),
            Target(
                Path(
                    str(request.target().path())[
                        len(self.prefix.rstrip("/")) :
                    ]
                    or "/"
                ),
                request.target().query(),
            ),
            request.headers(),
            request.body(),
            request.identity(),
        )
