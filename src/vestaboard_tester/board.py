import asyncio
import time
from dataclasses import dataclass

import httpx


class BoardError(RuntimeError):
    pass


@dataclass(frozen=True)
class WriteResult:
    attempts: int
    elapsed_ms: int
    status: str


class LocalVestaboard:
    def __init__(
        self,
        host: str,
        api_key: str,
        *,
        verify_timeout: float = 8.0,
        poll_interval: float = 0.25,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.url = f"http://{host}:7000/local-api/message"
        self.headers = {"X-Vestaboard-Local-Api-Key": api_key}
        self.verify_timeout = verify_timeout
        self.poll_interval = poll_interval
        self._client = client or httpx.AsyncClient(timeout=5.0)
        self._owns_client = client is None

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def read(self) -> list[list[int]]:
        try:
            response = await self._client.get(self.url, headers=self.headers)
            response.raise_for_status()
            payload = response.json()
        except ValueError as exc:
            raise BoardError("Vestaboard returned invalid JSON") from exc
        except httpx.HTTPError as exc:
            raise BoardError(f"Could not read Vestaboard: {exc}") from exc
        matrix = payload.get("message", payload) if isinstance(payload, dict) else payload
        if not self._valid_matrix(matrix):
            raise BoardError("Vestaboard returned an invalid 6x22 character matrix")
        return matrix

    @staticmethod
    def _valid_matrix(matrix: object) -> bool:
        return (
            isinstance(matrix, list)
            and len(matrix) == 6
            and all(
                isinstance(row, list)
                and len(row) == 22
                and all(type(code) is int for code in row)
                for row in matrix
            )
        )

    async def write_verified(self, matrix: list[list[int]]) -> WriteResult:
        started = time.monotonic()
        post_error: httpx.HTTPError | None = None
        attempts = 1
        try:
            response = await self._client.post(self.url, headers=self.headers, json=matrix)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            post_error = exc

        deadline = time.monotonic() + self.verify_timeout
        while time.monotonic() < deadline:
            try:
                if await self.read() == matrix:
                    status = "target_observed_after_post_error" if post_error else "write_confirmed"
                    return WriteResult(
                        attempts,
                        round((time.monotonic() - started) * 1000),
                        status,
                    )
            except BoardError:
                pass
            await asyncio.sleep(self.poll_interval)

        if post_error is not None:
            message = f"Write failed and could not be verified: {post_error}"
            raise BoardError(message) from post_error
        raise BoardError("Vestaboard did not report the requested layout before timeout")
