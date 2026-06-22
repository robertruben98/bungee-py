"""Tests for the exception hierarchy."""

from bungee import BungeeAPIError, BungeeError


def test_api_error_is_a_bungee_error() -> None:
    assert issubclass(BungeeAPIError, BungeeError)


def test_api_error_message_includes_status_and_text() -> None:
    err = BungeeAPIError(message="boom", status_code=400)
    assert "400" in str(err)
    assert "boom" in str(err)


def test_api_error_carries_fields() -> None:
    err = BungeeAPIError(
        message="Not Found",
        status_code=404,
        api_status_code=404,
        error="Not Found",
    )
    assert err.status_code == 404
    assert err.api_status_code == 404
    assert err.error == "Not Found"
    assert err.message == "Not Found"
