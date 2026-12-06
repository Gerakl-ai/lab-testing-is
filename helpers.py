"""Общие константы и функции для автотестов Restful Booker."""
import random

import requests

BASE_URL = "https://restful-booker.herokuapp.com"
TIMEOUT = 30
JSON_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
}


def booking_data(firstname="Ivan", lastname="Petrov", **overrides):
    """JSON нового бронирования (цена случайная, поля можно переопределить)."""
    payload = {
        "firstname": firstname,
        "lastname": lastname,
        "totalprice": random.randint(100, 1000),
        "depositpaid": True,
        "bookingdates": {
            "checkin": "2027-05-01",
            "checkout": "2027-05-05",
        },
        "additionalneeds": "Breakfast",
    }
    payload.update(overrides)
    return payload


def get_auth_token():
    """Получение токена для защищённых операций (POST /auth)."""
    response = requests.post(
        f"{BASE_URL}/auth",
        json={"username": "admin", "password": "password123"},
        headers=JSON_HEADERS,
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, response.text
    token = response.json().get("token")
    assert token, response.text
    return token
