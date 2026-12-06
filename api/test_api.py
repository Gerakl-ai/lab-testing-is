"""
Автотесты REST API Restful Booker (задания 1–7 методички).
Студент: Полькин Г.С., группа ПИ-124.
Запуск: pytest api/test_api.py -v
"""
import random

import requests

from helpers import (
    BASE_URL,
    JSON_HEADERS,
    TIMEOUT,
    booking_data,
    get_auth_token,
)


def test_ping():
    """GET /ping: сервис доступен, успешный код 201 (особенность учебного API)."""
    response = requests.get(f"{BASE_URL}/ping", timeout=TIMEOUT)
    assert response.status_code == 201


def test_get_booking_ids():
    """Проверка получения списка бронирований."""
    response = requests.get(f"{BASE_URL}/booking", timeout=TIMEOUT)

    assert response.status_code == 200
    bookings = response.json()

    assert isinstance(bookings, list)
    assert len(bookings) > 0
    assert "bookingid" in bookings[0]


def test_get_existing_booking():
    """Проверка получения существующего бронирования."""
    ids_response = requests.get(f"{BASE_URL}/booking", timeout=TIMEOUT)
    assert ids_response.status_code == 200

    bookings = ids_response.json()
    assert len(bookings) > 0

    booking_id = bookings[0]["bookingid"]
    response = requests.get(
        f"{BASE_URL}/booking/{booking_id}",
        headers={"Accept": "application/json"},
        timeout=TIMEOUT,
    )

    assert response.status_code == 200
    booking = response.json()

    assert "firstname" in booking
    assert "lastname" in booking
    assert "totalprice" in booking
    assert "depositpaid" in booking
    assert "bookingdates" in booking
    assert isinstance(booking["firstname"], str)
    assert isinstance(booking["totalprice"], int)


def test_filter_bookings_by_firstname():
    """Фильтрация списка бронирований по firstname."""
    response = requests.get(
        f"{BASE_URL}/booking",
        params={"firstname": "Jim"},
        timeout=TIMEOUT,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_create_booking():
    """Проверка создания бронирования (POST /booking возвращает 200, не 201)."""
    new_booking = booking_data(
        firstname="Test" + str(random.randint(1000, 9999)),
        lastname="User",
    )

    response = requests.post(
        f"{BASE_URL}/booking",
        json=new_booking,
        headers=JSON_HEADERS,
        timeout=TIMEOUT,
    )

    assert response.status_code == 200
    result = response.json()

    assert "bookingid" in result
    assert isinstance(result["bookingid"], int)
    assert "booking" in result
    assert result["booking"]["firstname"] == new_booking["firstname"]
    assert result["booking"]["lastname"] == new_booking["lastname"]
    assert result["booking"]["totalprice"] == new_booking["totalprice"]


def test_get_auth_token():
    """Токен выдаётся при верных учётных данных и передаётся в Cookie."""
    token = get_auth_token()
    auth_headers = {"Cookie": f"token={token}"}
    assert auth_headers["Cookie"].startswith("token=")
    assert len(token) > 5


def test_update_booking():
    """Проверка полного обновления бронирования (PUT) и проверка GET."""
    original = booking_data("BeforeUpdate", "User")
    create_response = requests.post(
        f"{BASE_URL}/booking", json=original, headers=JSON_HEADERS, timeout=TIMEOUT
    )
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    token = get_auth_token()
    updated = booking_data("AfterUpdate", "UpdatedUser")

    update_response = requests.put(
        f"{BASE_URL}/booking/{booking_id}",
        json=updated,
        headers={
            "Cookie": f"token={token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        timeout=TIMEOUT,
    )

    assert update_response.status_code == 200
    result = update_response.json()
    assert result["firstname"] == updated["firstname"]
    assert result["lastname"] == updated["lastname"]
    assert result["totalprice"] == updated["totalprice"]

    check_response = requests.get(
        f"{BASE_URL}/booking/{booking_id}",
        headers={"Accept": "application/json"},
        timeout=TIMEOUT,
    )
    assert check_response.status_code == 200
    assert check_response.json()["firstname"] == updated["firstname"]


def test_delete_booking():
    """Проверка удаления бронирования (DELETE возвращает 201 — особенность API)."""
    new_booking = booking_data("DeleteTest", "User")
    create_response = requests.post(
        f"{BASE_URL}/booking", json=new_booking, headers=JSON_HEADERS, timeout=TIMEOUT
    )
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    token = get_auth_token()
    delete_response = requests.delete(
        f"{BASE_URL}/booking/{booking_id}",
        headers={"Cookie": f"token={token}"},
        timeout=TIMEOUT,
    )

    # По методичке успешное удаление в этом учебном API даёт 201 Created.
    assert delete_response.status_code == 201

    check_response = requests.get(
        f"{BASE_URL}/booking/{booking_id}", timeout=TIMEOUT
    )
    assert check_response.status_code == 404


def test_booking_crud_lifecycle():
    """Полный жизненный цикл бронирования: Create – Read – Update – Delete."""
    initial_data = booking_data("CRUDTest", "Initial")
    create_response = requests.post(
        f"{BASE_URL}/booking", json=initial_data, headers=JSON_HEADERS, timeout=TIMEOUT
    )
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    get_response = requests.get(
        f"{BASE_URL}/booking/{booking_id}",
        headers={"Accept": "application/json"},
        timeout=TIMEOUT,
    )
    assert get_response.status_code == 200
    assert get_response.json()["firstname"] == initial_data["firstname"]

    token = get_auth_token()
    updated_data = booking_data("CRUDTestUpdated", "Updated")
    update_response = requests.put(
        f"{BASE_URL}/booking/{booking_id}",
        json=updated_data,
        headers={
            "Cookie": f"token={token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        timeout=TIMEOUT,
    )
    assert update_response.status_code == 200
    assert update_response.json()["firstname"] == updated_data["firstname"]

    delete_response = requests.delete(
        f"{BASE_URL}/booking/{booking_id}",
        headers={"Cookie": f"token={token}"},
        timeout=TIMEOUT,
    )
    assert delete_response.status_code == 201

    final_response = requests.get(
        f"{BASE_URL}/booking/{booking_id}", timeout=TIMEOUT
    )
    assert final_response.status_code == 404
