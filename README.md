# Chel3D CRM + Telegram Bot Builder

Готовая система под ваш сценарий:
- Telegram-бот для сбора заказов.
- CRM сайт (админка по паролю) с dashboard.
- Конструктор сценария бота: узлы и связи, редактирование текста/кнопок/фото, публикация.
- Ответ клиенту из CRM прямо в ЛС через бота.
- Хранение в MySQL.

## Что реализовано
- Роли: admin (ограничен API + UI).
- Статусы заявок: `new`, `in_work`, `done`, `cancelled`.
- Dashboard: количество заказов по статусам.
- Клиенты сохраняются по `telegram_id` + `telegram_username`.
- Бот уведомляет менеджера в Telegram chat id `5288005751` о новой заявке.
- Конструктор работает через JSON редактор узлов и связей, далее publish.

## Запуск
```bash
cp .env.example .env
# заполните BOT_TOKEN

docker compose up --build
```

CRM: `http://localhost:8000`

Логин по умолчанию:
- username: `admin`
- password: `admin123`

## Структура
- `backend/app/main.py` — API, auth, dashboard, orders, flow builder.
- `backend/app/bot_service.py` — Telegram bot runtime (polling).
- `backend/app/models.py` — MySQL модели.
- `backend/static/index.html` — CRM UI.

## Важно
- Стоимость не рассчитывается (по вашему требованию).
- Пользователь может оставить заявку в любой момент (текст/фото/файл).
- Для фото в сообщениях узлов используйте `image_url` в node.
