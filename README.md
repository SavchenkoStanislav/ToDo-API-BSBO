# ToDo API

Учебный API списка задач по матрице Эйзенхауэра. Часть 1.
В примере используются четыре задачи из стартового проекта,
хранящиеся в памяти приложения.

**Автор решения:** Савченко Станислав.

## Технологии

Python 3.11+, FastAPI, Pydantic, Uvicorn.

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate       # Linux и macOS
# Git Bash на Windows: source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

API: http://127.0.0.1:8000/  
Swagger UI: http://127.0.0.1:8000/docs

## Запросы

| Метод и путь | Ответ |
| --- | --- |
| `GET /` | Название, описание, версия и контакт автора. |
| `GET /tasks` | Все задачи и их количество. |
| `GET /tasks/quadrant/Q1` | Задачи квадранта Q1. Допустимы Q1–Q4. |
| `GET /tasks/stats` | Общее число задач, разбивка по квадрантам и статусам. |
| `GET /tasks/status/completed` | Выполненные задачи. `pending` выводит невыполненные. |
| `GET /tasks/search?q=проект` | Поиск по названию и описанию без учёта регистра. |
| `GET /tasks/1` | Полная карточка задачи с ID 1. |

Неизвестный квадрант возвращает HTTP 400, неизвестная задача или статус
возвращают HTTP 404. Поиск возвращает HTTP 422, если после удаления пробелов
запрос короче двух символов, и HTTP 404, если совпадений нет.
