import httpx
import pytest
import respx

from vestaboard_tester.board import BoardError, LocalVestaboard

URL = "http://192.0.2.1:7000/local-api/message"
MATRIX = [[1] * 22 for _ in range(6)]


@respx.mock
async def test_write_posts_raw_matrix_and_verifies_readback() -> None:
    post = respx.post(URL, headers={"X-Vestaboard-Local-Api-Key": "secret"}).mock(
        return_value=httpx.Response(200, json={"ok": True})
    )
    respx.get(URL).mock(return_value=httpx.Response(200, json={"message": MATRIX}))
    board = LocalVestaboard("192.0.2.1", "secret")
    try:
        result = await board.write_verified(MATRIX)
    finally:
        await board.close()
    assert post.calls[0].request.content == httpx.Request("POST", URL, json=MATRIX).content
    assert result.attempts == 1
    assert result.status == "write_confirmed"


@respx.mock
async def test_ambiguous_post_timeout_can_be_verified() -> None:
    respx.post(URL).mock(side_effect=httpx.ReadTimeout("late response"))
    respx.get(URL).mock(return_value=httpx.Response(200, json=MATRIX))
    board = LocalVestaboard("192.0.2.1", "secret")
    try:
        result = await board.write_verified(MATRIX)
        assert result.attempts == 1
        assert result.status == "target_observed_after_post_error"
    finally:
        await board.close()


@respx.mock
async def test_malformed_readback_is_actionable() -> None:
    respx.get(URL).mock(return_value=httpx.Response(200, json={"message": [[1]]}))
    board = LocalVestaboard("192.0.2.1", "secret")
    try:
        with pytest.raises(BoardError, match="invalid 6x22"):
            await board.read()
    finally:
        await board.close()


@respx.mock
async def test_mismatch_times_out() -> None:
    respx.post(URL).mock(return_value=httpx.Response(200))
    respx.get(URL).mock(return_value=httpx.Response(200, json=[[0] * 22 for _ in range(6)]))
    board = LocalVestaboard("192.0.2.1", "secret", verify_timeout=0.01, poll_interval=0)
    try:
        with pytest.raises(BoardError, match="did not report"):
            await board.write_verified(MATRIX)
    finally:
        await board.close()
