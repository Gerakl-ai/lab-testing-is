"""Дополнительная практика: последовательность из 8 запросов (как в документации apidoc)."""
import json
import requests

BASE = "https://restful-booker.herokuapp.com"
T = 30


def show(n, title, r, body=True):
    print(f"\n=== Шаг {n}: {title}")
    print(f"{r.request.method} {r.request.url}  ->  {r.status_code} {r.reason}")
    if body:
        txt = r.text if len(r.text) < 400 else r.text[:400] + " ...(обрезано)"
        print("Тело ответа:", txt)


r = requests.get(f"{BASE}/ping", timeout=T); show(1, "GET /ping", r)
r = requests.post(f"{BASE}/auth", json={"username": "admin", "password": "password123"}, timeout=T)
token = r.json()["token"]; show(2, "POST /auth", r)
r = requests.get(f"{BASE}/booking", timeout=T); show(3, "GET /booking (список ID)", r)
data = {"firstname": "German", "lastname": "Polkin", "totalprice": 555, "depositpaid": True,
        "bookingdates": {"checkin": "2027-05-01", "checkout": "2027-05-05"}, "additionalneeds": "Breakfast"}
r = requests.post(f"{BASE}/booking", json=data, timeout=T); show(4, "POST /booking", r)
bid = r.json()["bookingid"]
r = requests.get(f"{BASE}/booking/{bid}", headers={"Accept": "application/json"}, timeout=T); show(5, f"GET /booking/{bid}", r)
data["firstname"] = "Germann"; data["totalprice"] = 777
r = requests.put(f"{BASE}/booking/{bid}", json=data, headers={"Cookie": f"token={token}", "Accept": "application/json"}, timeout=T); show(6, f"PUT /booking/{bid}", r)
r = requests.delete(f"{BASE}/booking/{bid}", headers={"Cookie": f"token={token}"}, timeout=T); show(7, f"DELETE /booking/{bid}", r)
r = requests.get(f"{BASE}/booking/{bid}", timeout=T); show(8, f"GET /booking/{bid} после удаления", r)
print("\nPUT без токена:")
r = requests.post(f"{BASE}/booking", json=data, timeout=T); bid2 = r.json()["bookingid"]
r = requests.put(f"{BASE}/booking/{bid2}", json=data, timeout=T); show("доп.", "PUT без токена", r)
