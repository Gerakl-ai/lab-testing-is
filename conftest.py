"""Фикстуры pytest: токен авторизации и заранее созданное бронирование."""
import pytest
import requests

from helpers import (
    BASE_URL,
    JSON_HEADERS,
    TIMEOUT,
    booking_data,
    get_auth_token,
)


@pytest.fixture
def auth_token():
    """Токен авторизации, выдаваемый сервисом на каждый тест заново."""
    return get_auth_token()


@pytest.fixture
def auth_headers(auth_token):
    """Заголовки JSON + Cookie с действующим токеном."""
    return {**JSON_HEADERS, "Cookie": f"token={auth_token}"}


@pytest.fixture
def created_booking():
    """Создаёт бронирование и после теста пытается его удалить."""
    payload = booking_data("Fixture", "User")
    response = requests.post(
        f"{BASE_URL}/booking",
        json=payload,
        headers=JSON_HEADERS,
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, response.text
    booking_id = response.json()["bookingid"]
    yield booking_id, payload
    try:
        token = get_auth_token()
        requests.delete(
            f"{BASE_URL}/booking/{booking_id}",
            headers={"Cookie": f"token={token}"},
            timeout=TIMEOUT,
        )
    except Exception:
        pass
