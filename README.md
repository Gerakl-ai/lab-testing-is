# Автотесты REST API Restful Booker

Лабораторная работа по дисциплине «Тестирование информационных систем».
Студент: Полькин Г.С., группа ПИ-124 (ВлГУ, ИИТЭ, кафедра ВТиСУ).

Репозиторий: https://github.com/Gerakl-ai/lab-testing-is

Учебный сервис: https://restful-booker.herokuapp.com  
Документация API: https://restful-booker.herokuapp.com/apidoc/index.html

## Что внутри

- `conftest.py` — базовый URL, функция `booking_data()`, фикстуры `auth_token`, `auth_headers`, `created_booking`
- `api/test_api.py` — позитивные проверки и CRUD (задания 1–7 методички)
- `api/test_errors.py` — обработка ошибок (задание 8 методички; на паре — «7 задание, проверить ошибки»): негативные сценарии, в том числе известные дефекты API (`xfail`)
- `api/manual_sequence.py` — последовательность из 8 запросов из документации (скрипт, не pytest)

## Запуск

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```

В PyCharm: интерпретатор — `.venv`, конфигурации запуска:

- `pytest: все тесты` — весь набор
- `pytest: API` — только `api/test_api.py`
- `pytest: ошибки` — только `api/test_errors.py`
- `manual_sequence` — скрипт из документации

## Про дефекты API

Часть негативных тестов помечена `@pytest.mark.xfail(..., strict=True)`.
Они проверяют *правильное* REST-поведение (например, 400 или 404), а учебный сервис отвечает иначе (500 или 405). Pytest отмечает их как `XFAIL` (известный дефект). Если сервис исправят, тест станет `XPASS` — маркер нужно снять.
