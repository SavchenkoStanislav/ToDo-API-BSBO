# ToDo API

Учебный API списка задач по матрице Эйзенхауэра. Части 1–3.
В примере используются четыре задачи из стартового проекта,
хранящиеся в памяти приложения. Новые задачи также хранятся в памяти.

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
| `GET /` | Приветствие и метаданные API. |
| `GET /api/v1/tasks` | Все задачи и их количество. |
| `GET /api/v1/tasks/quadrant/Q1` | Фильтр по квадранту Q1–Q4. |
| `GET /api/v1/tasks/status/completed` | Выполненные задачи. Для невыполненных укажите `pending`. |
| `GET /api/v1/tasks/search?q=проект` | Поиск по названию и описанию. |
| `GET /api/v1/stats/` | Количество задач по квадрантам и статусам. |
| `GET /api/v1/tasks/1` | Карточка задачи с ID 1. |
| `POST /api/v1/tasks/` | Создание задачи, HTTP 201. |
| `PUT /api/v1/tasks/1` | Обновление переданных полей и пересчёт квадранта. |
| `PATCH /api/v1/tasks/1/complete` | Завершение задачи с отметкой времени. |
| `DELETE /api/v1/tasks/1` | Удаление задачи, HTTP 204 без тела. |

Для создания задачи укажите `title` (3–100 символов), `is_important`
и `is_urgent`. Поле `description` необязательное, до 500 символов.
Лишние поля возвращают HTTP 422. В PUT пропущенные поля сохраняются,
а `description: null` очищает описание. При повторном завершении
сохраняется исходная отметка времени.

Пример тела для `POST /api/v1/tasks/`:

```json
{
  "title": "Подготовить отчёт",
  "description": "Проверить ответы в Swagger UI",
  "is_important": true,
  "is_urgent": false
}
```

Все записи находятся в памяти и сбрасываются после перезапуска приложения.
