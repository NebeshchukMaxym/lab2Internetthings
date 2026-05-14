# Лабораторна робота №2 — Store API

Сервіс **Store** для системи моніторингу дорожнього покриття.
Реалізує REST API (CRUD) та WebSocket-канал для збереження проаналізованих
даних від Edge у PostgreSQL та сповіщення UI-клієнтів про оновлення.

## Стек

- **FastAPI** — REST + WebSocket
- **SQLAlchemy 2.0 (Core)** — робота з БД
- **PostgreSQL 16** — сховище даних
- **pgAdmin 4** — веб-інтерфейс адміністрування
- **Docker Compose** — оркестрація

## Структура проєкту

```
.
├── config.py
├── main.py
├── requirements.txt
├── Dockerfile
├── README.md
└── docker/
    ├── docker-compose.yaml
    └── db/
        └── structure.sql
```

## Запуск

```bash
cd docker
docker-compose up --build
```

Сервіси стають доступні на:

| Сервіс            | URL                              |
|-------------------|----------------------------------|
| FastAPI (Swagger) | http://127.0.0.1:8000/docs       |
| pgAdmin           | http://127.0.0.1:5050            |
| PostgreSQL        | localhost:5432                   |

**Логін pgAdmin:** `admin@admin.com` / пароль `root`

**Реєстрація сервера в pgAdmin** (один раз після першого запуску):
- Host: `postgres_db`
- Port: `5432`
- Username: `user`
- Password: `pass`
- Database: `test_db`

## API

| Метод   | Шлях                                      | Опис                                  |
|---------|-------------------------------------------|---------------------------------------|
| POST    | `/processed_agent_data/`                  | Створення (приймає список записів)    |
| GET     | `/processed_agent_data/`                  | Список усіх записів                   |
| GET     | `/processed_agent_data/{id}`              | Отримати запис за id                  |
| PUT     | `/processed_agent_data/{id}`              | Оновити запис                         |
| DELETE  | `/processed_agent_data/{id}`              | Видалити запис                        |
| WS      | `/ws/`                                    | Підписка на оновлення (WebSocket)     |

### Приклад тіла запиту (POST / PUT)

POST приймає **список** об'єктів. Один елемент списку:

```json
{
  "road_state": "pothole",
  "agent_data": {
    "accelerometer": { "x": 100.5, "y": -50.2, "z": 9.8 },
    "gps":           { "latitude": 50.4501, "longitude": 30.5234 },
    "timestamp":     "2026-05-14T12:30:00"
  }
}
```

## User story for testing

| #  | Дія                                       | Очікуваний результат                                   |
|----|-------------------------------------------|--------------------------------------------------------|
| 1  | POST ProcessedAgentData (1)               | Додано запис з id=1                                    |
| 2  | POST ProcessedAgentData (2)               | Додано запис з id=2                                    |
| 3  | POST ProcessedAgentData (3)               | Додано запис з id=3                                    |
| 4  | GET список всіх ProcessedAgentData        | Повернуто 3 записи (1, 2, 3)                           |
| 5  | DELETE ProcessedAgentData (2)             | Запис з id=2 видалено                                  |
| 6  | GET список всіх ProcessedAgentData        | Повернуто 2 записи (1, 3)                              |
| 7  | PUT ProcessedAgentData (3)                | Запис з id=3 оновлено                                  |
