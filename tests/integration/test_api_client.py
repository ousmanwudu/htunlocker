from unittest.mock import MagicMock, patch
from flash_desktop.api.client import ApiClient


def test_login_stores_tokens(mock_client):
    with patch.object(mock_client._http, "post") as mock_post:
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {"access_token": "A",
                          "refresh_token": "R"},
        )
        with patch("flash_desktop.api.client.TokenStore"):
            mock_client.login("alice", "pw")
    assert mock_client._access == "A"
    assert mock_client._refresh == "R"


def test_refresh_on_401(mock_client):
    mock_client._access = "expired"
    mock_client._refresh = "valid"

    responses = [
        MagicMock(status_code=401),
        MagicMock(status_code=200, json=lambda: {"ok": True}),
    ]
    refresh = MagicMock(
        status_code=200,
        json=lambda: {"access_token": "new",
                      "refresh_token": "new_r"},
    )

    mock_client._http.request = lambda m, p, **kw: responses.pop(0)
    mock_client._http.post = lambda p, **kw: refresh

    r = mock_client.get("/test")
    assert r.status_code == 200
    assert mock_client._access == "new"
    assert mock_client._refresh == "new_r"