from http import HTTPStatus

from plum import dispatch

_ERROR_CODES = frozenset(code for code in HTTPStatus if 400 <= code < 600)


class Status:
    def __init__(self, code: int):
        self.value = code

    def code(self) -> int:
        if self.value not in _ERROR_CODES:
            raise Exception(f"Status code {self.value} is not supported")
        return self.value

    def phrase(self) -> str:
        return HTTPStatus(self.code()).phrase


class Abort(Exception):
    @dispatch
    def __init__(self, code: int):
        self.__init__(code, Status(code).phrase())

    @dispatch
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code

    def status(self) -> int:
        return Status(self.code).code()
