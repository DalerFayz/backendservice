# Network Backend MVP

## Запуск
1. Создать `.env` на основе `.env.example`.
2. Запуск через Docker:

```bash
docker compose up --build
```

3. Миграции:

```bash
docker compose run --rm app alembic upgrade head
```

## Основные эндпоинты
- `POST /users` — создать пользователя по `telegram_id`
- `POST /subscription/trial?telegram_id=...` — выдать trial (admin)
- `POST /subscription/extend?telegram_id=...` — продлить подписку (admin)
- `POST /subscription/cancel?telegram_id=...` — отменить подписку (admin)
- `POST /billing/webhook` — webhook оплаты (HMAC подпись)
- `GET /config?telegram_id=...` — получить конфиг
- `GET /events/pull` — получить события для Telegram-бота (admin)
- `GET /admin/stats` — базовая аналитика (admin)

## Авторизация admin
Передавайте заголовок:
```
Authorization: Bearer <ADMIN_TOKEN>
```

## Webhook подпись
Подпись передаётся в заголовке `X-Signature` и вычисляется как:
```
hex(hmac_sha256(WEBHOOK_SECRET, raw_body))
```

## База данных
Схема создаётся миграцией `alembic/versions/0001_init.py`.

## Сетевые сервера
Таблица `network_servers` хранит параметры 3x-ui. Выбор сервера — по минимальному числу активных клиентов.

Если `NETWORK_MOCK=true`, конфигурация генерируется как `mock-config://<telegram_id>`.

## Фоновые задачи
Celery beat каждые 5–10 минут:
- проверка просроченных подписок
- базовая проверка доступности серверов

## Бэкап
Добавьте cron на стороне хоста, например:
```
0 3 * * * docker exec <db_container> pg_dump -U postgres app > /backup/app_$(date +\%F).sql
```
