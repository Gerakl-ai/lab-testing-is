"""
Проверка обработки ошибок Restful Booker.

В методичке это задание 8 (несуществующий ID и операция без авторизации).
На паре преподаватель сформулировал: «7 задание — проверить ошибки и т.п.»
Ниже — расширенный набор негативных проверок.

Тесты с @pytest.mark.xfail(strict=True) фиксируют дефекты API:
они ожидают корректное REST-поведение (например, 400 или 404),
а сервис сейчас отвечает иначе. Когда дефект исправят, pytest пометит
тест как XPASS, и маркер нужно будет снять.
"""
import json

import pytest
import requests

from helpers import BASE_URL, JSON_HEADERS, TIMEOUT, booking_data

MISSING_ID = 99999999

# Сообщение о дефекте вынесено в константы, чтобы и тест, и отчёт говорили одно и то же.
DEFECT_500_VS_400 = (
    "Дефект API: при некорректном теле запроса ожидали 400 Bad Request, "
    "фактически 500 Internal Server Error"
)
DEFECT_200_VS_400 = (
    "Дефект API: при невалидных значениях полей ожидали 400 Bad Request, "
    "фактически 200 OK (данные приняты)"
)
DEFECT_405_VS_404 = (
    "Дефект API: при обращении к несуществующему бронированию ожидали 404 Not Found, "
    "фактически 405 Method Not Allowed"
)


# ---------------------------------------------------------------------------
# Неверные учётные данные (документированное поведение сервиса: 200 + reason)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "payload",
    [
        {"username": "admin", "password": "wrong"},
        {"username": "nope", "password": "password123"},
        {},
        {"username": "admin"},
    ],
    ids=["wrong_password", "wrong_username", "empty_body", "missing_password"],
)
def test_auth_with_invalid_credentials(payload):
    """POST /auth с неверными данными: 200 и {"reason": "Bad credentials"}."""
    response = requests.post(
        f"{BASE_URL}/auth", json=payload, headers=JSON_HEADERS, timeout=TIMEOUT
    )
    # Учебный API не возвращает 401; такое поведение описано его собственным ответом.
    assert response.status_code == 200
    body = response.json()
    assert body.get("reason") == "Bad credentials"
    assert "token" not in body


# ---------------------------------------------------------------------------
# Защищённые операции без токена и с неверным токеном — 403
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_protected_operation_without_token(created_booking, method):
    """PUT / PATCH / DELETE без Cookie с токеном должны возвращать 403."""
    booking_id, original = created_booking
    url = f"{BASE_URL}/booking/{booking_id}"

    if method == "put":
        response = requests.put(
            url, json=booking_data("ShouldNotUpdate", "User"),
            headers=JSON_HEADERS, timeout=TIMEOUT,
        )
    elif method == "patch":
        response = requests.patch(
            url, json={"firstname": "ShouldNotUpdate"},
            headers=JSON_HEADERS, timeout=TIMEOUT,
        )
    else:
        response = requests.delete(url, headers=JSON_HEADERS, timeout=TIMEOUT)

    assert response.status_code == 403
    assert "Forbidden" in response.text

    # Запись не должна измениться / исчезнуть.
    check = requests.get(url, headers={"Accept": "application/json"}, timeout=TIMEOUT)
    assert check.status_code == 200
    assert check.json()["firstname"] == original["firstname"]


@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_protected_operation_with_invalid_token(created_booking, method):
    """PUT / PATCH / DELETE с заведомо неверным токеном — 403."""
    booking_id, original = created_booking
    url = f"{BASE_URL}/booking/{booking_id}"
    headers = {**JSON_HEADERS, "Cookie": "token=notarealtoken"}

    if method == "put":
        response = requests.put(
            url, json=booking_data("ShouldNotUpdate", "User"),
            headers=headers, timeout=TIMEOUT,
        )
    elif method == "patch":
        response = requests.patch(
            url, json={"firstname": "ShouldNotUpdate"},
            headers=headers, timeout=TIMEOUT,
        )
    else:
        response = requests.delete(url, headers=headers, timeout=TIMEOUT)

    assert response.status_code == 403
    assert "Forbidden" in response.text

    check = requests.get(url, headers={"Accept": "application/json"}, timeout=TIMEOUT)
    assert check.status_code == 200
    assert check.json()["firstname"] == original["firstname"]


def test_update_without_authentication(created_booking):
    """Задание методички: попытка PUT без токена — 403."""
    booking_id, _ = created_booking
    response = requests.put(
        f"{BASE_URL}/booking/{booking_id}",
        json=booking_data("ShouldNotUpdate", "User"),
        headers={"Content-Type": "application/json"},
        timeout=TIMEOUT,
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Несуществующий идентификатор
# ---------------------------------------------------------------------------
def test_get_nonexistent_booking():
    """GET /booking/{id} с несуществующим ID — 404 Not Found."""
    response = requests.get(
        f"{BASE_URL}/booking/{MISSING_ID}",
        headers={"Accept": "application/json"},
        timeout=TIMEOUT,
    )
    assert response.status_code == 404
    assert "Not Found" in response.text


def test_get_nonexistent_booking_non_numeric():
    """GET /booking/abc (нечисловой id) — 404 Not Found."""
    response = requests.get(
        f"{BASE_URL}/booking/abc",
        headers={"Accept": "application/json"},
        timeout=TIMEOUT,
    )
    assert response.status_code == 404


@pytest.mark.xfail(reason=DEFECT_405_VS_404, strict=True)
@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_mutate_nonexistent_booking(auth_headers, method):
    """PUT / PATCH / DELETE несуществующего id должны возвращать 404, не 405."""
    url = f"{BASE_URL}/booking/{MISSING_ID}"
    if method == "put":
        response = requests.put(
            url, json=booking_data("Ghost", "User"),
            headers=auth_headers, timeout=TIMEOUT,
        )
    elif method == "patch":
        response = requests.patch(
            url, json={"firstname": "Ghost"},
            headers=auth_headers, timeout=TIMEOUT,
        )
    else:
        response = requests.delete(url, headers=auth_headers, timeout=TIMEOUT)

    assert response.status_code == 404, (
        f"ожидали 404 Not Found, получили {response.status_code} {response.text}"
    )


# ---------------------------------------------------------------------------
# Некорректное тело POST /booking — ожидаем 400, API отвечает 500
# ---------------------------------------------------------------------------
def _post_booking(kwargs):
    return requests.post(f"{BASE_URL}/booking", timeout=TIMEOUT, **kwargs)


@pytest.mark.xfail(reason=DEFECT_500_VS_400, strict=True)
@pytest.mark.parametrize(
    "kwargs",
    [
        {"json": {}, "headers": JSON_HEADERS},
        {"json": {"lastname": "User", "totalprice": 100, "depositpaid": True,
                  "bookingdates": {"checkin": "2027-05-01", "checkout": "2027-05-05"}},
         "headers": JSON_HEADERS},
        {"json": {"firstname": "Ivan", "lastname": "User", "totalprice": 100,
                  "depositpaid": True},
         "headers": JSON_HEADERS},
        {"json": booking_data(totalprice=None), "headers": JSON_HEADERS},
        {"headers": JSON_HEADERS},
        {"data": "not-json", "headers": {"Content-Type": "text/plain", "Accept": "application/json"}},
        {"data": json.dumps(booking_data()),
         "headers": {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"}},
    ],
    ids=[
        "empty_json",
        "missing_firstname",
        "missing_bookingdates",
        "totalprice_null",
        "no_body",
        "plain_text_body",
        "form_urlencoded",
    ],
)
def test_create_booking_invalid_body(kwargs):
    """Некорректное тело или Content-Type при создании: ожидаем 400, не 500."""
    response = _post_booking(kwargs)
    assert response.status_code == 400, (
        f"ожидали 400 Bad Request, получили {response.status_code} {response.text}"
    )


# ---------------------------------------------------------------------------
# Слабая валидация: невалидные значения принимаются с 200
# ---------------------------------------------------------------------------
@pytest.mark.xfail(reason=DEFECT_200_VS_400, strict=True)
@pytest.mark.parametrize(
    "overrides",
    [
        {"totalprice": "cheap"},
        {"depositpaid": "yes"},
        {"bookingdates": {"checkin": "not-a-date", "checkout": "2027-05-05"}},
        {"bookingdates": {"checkin": "2027-05-10", "checkout": "2027-05-01"}},
    ],
    ids=[
        "totalprice_string",
        "depositpaid_string",
        "invalid_date_format",
        "checkout_before_checkin",
    ],
)
def test_create_booking_rejects_invalid_values(overrides):
    """Невалидные типы и даты не должны приниматься (ожидаем 400)."""
    payload = booking_data(**overrides)
    response = requests.post(
        f"{BASE_URL}/booking", json=payload, headers=JSON_HEADERS, timeout=TIMEOUT
    )
    assert response.status_code == 400, (
        f"ожидали 400 Bad Request, получили {response.status_code} {response.text}"
    )


def test_update_with_wrong_content_type(created_booking, auth_token):
    """PUT с токеном, но с Content-Type: text/plain — 400 Bad Request."""
    booking_id, _ = created_booking
    response = requests.put(
        f"{BASE_URL}/booking/{booking_id}",
        data=json.dumps(booking_data("Wrong", "Type")),
        headers={
            "Cookie": f"token={auth_token}",
            "Content-Type": "text/plain",
            "Accept": "application/json",
        },
        timeout=TIMEOUT,
    )
    assert response.status_code == 400
    assert "Bad Request" in response.text
