# Koilof Lead Finder

MVP-приложение для этичного поиска теплых лидов: компания добавляется из CSV, вручную или через официальный API-провайдер, затем система проверяет сайт, считает приоритет, генерирует персональное сообщение и отправляет его только после ручного `approved`.

Проект не обходит защиты карт, не делает массовый браузерный скрейпинг и не отправляет сообщения компаниям из suppression list.

## Структура

```text
koilof-lead-finder/
  alembic/
    env.py
    versions/0001_initial.py
  app/
    api/routes.py
    core/config.py
    core/logging.py
    db/base.py
    db/session.py
    models/enums.py
    models/lead.py
    schemas/
    services/
      audit.py
      dashboard.py
      message_generation.py
      normalization.py
      scoring.py
      search_service.py
      sending.py
      search_providers/
    static/styles.css
    templates/
    __main__.py
    main.py
  examples/manual_import.csv
  tests/
  .env.example
  Dockerfile
  docker-compose.yml
  Makefile
  pyproject.toml
```

## Быстрый старт

```bash
cp .env.example .env
make up
```

В другом терминале примените миграции:

```bash
docker compose exec app alembic upgrade head
```

Админка будет доступна на `http://localhost:8000`, OpenAPI-документация — на `http://localhost:8000/docs`.

Локальный запуск без Docker:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

На Windows вместо `source` используйте `.venv\Scripts\activate`.

## Конфигурация

Пример `.env` лежит в `.env.example`.

```env
APP_ENV=local
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/koilof_leads
REDIS_URL=redis://localhost:6379/0
YANDEX_MAPS_API_KEY=
TWOGIS_API_KEY=
OPENAI_API_KEY=
LLM_PROVIDER=template
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_FROM_NAME=Koilof
TELEGRAM_BOT_TOKEN=
DAILY_EMAIL_LIMIT=30
SEND_DELAY_SECONDS=120
DRY_RUN=true
```

Секреты не хранятся в коде. В логах значения с `key`, `token`, `password`, `secret` редактируются.

## CSV-импорт

Файл-пример: `examples/manual_import.csv`.

```csv
name,city,category,address,phone,email,telegram,website_url,rating,reviews_count,source_external_id
Clinic Good Smile,Москва,стоматология,"ул. Лесная, 10","+7 (999) 111-22-33",hello@good-smile.example,@goodsmile,good-smile.example,4.6,87,manual-001
```

Импорт:

```bash
python -m app import-csv --path examples/manual_import.csv --city "Москва" --category "стоматология"
```

## CLI-сценарий

Создать таблицы без Alembic для локальной проверки:

```bash
python -m app init-db
```

Поиск через официальный API, если ключ есть в `.env`:

```bash
python -m app search --city "Москва" --category "стоматология" --source "2gis" --limit 50
```

Аудит, скоринг, генерация сообщения и dry-run отправка:

```bash
python -m app audit --company-id 1
python -m app score --company-id 1
python -m app generate-message --company-id 1 --channel email
python -m app approve --message-id 1
python -m app send-approved --limit 10
```

## API

Реализованные endpoints:

```text
POST /search
GET /companies
GET /companies/{id}
POST /companies/{id}/audit
POST /companies/{id}/score
POST /companies/{id}/generate-message
PATCH /messages/{id}
POST /messages/{id}/approve
POST /messages/{id}/send
POST /companies/{id}/suppress
GET /dashboard/stats
```

Также есть `POST /companies` для ручного создания лида в MVP.

## Провайдеры карт

`TwoGisSearchProvider` и `YandexMapsSearchProvider` используют официальные HTTP API при наличии ключей:

- `TWOGIS_API_KEY`
- `YANDEX_MAPS_API_KEY`

Если ключей нет, провайдеры возвращают пустой список. Это намеренное поведение: система не пытается собирать данные браузерным скрейпингом. Формат адаптеров вынесен в отдельные классы, чтобы быстро поправить маппинг после получения реального ответа API.

## Аудит сайта

`WebsiteAuditService` проверяет только главную страницу:

- доступность и HTTP status;
- HTTPS/SSL;
- redirects через финальный URL;
- title, meta description, H1;
- контакты, мессенджеры, CTA;
- viewport meta как базовый признак мобильной адаптации;
- примерное время загрузки;
- признаки analytics и CMS.

Глубокого краулинга нет. PageSpeed API можно добавить позже отдельным адаптером.

## Скоринг

Примеры весов:

- нет сайта: `+50`;
- сайт не открывается: `+45`;
- нет HTTPS: `+20`;
- нет мобильной адаптации: `+25`;
- пустой title/meta/H1: `+10` за пункт;
- нет контактов или CTA: `+20`;
- медленная страница: `+15`;
- устаревшая CMS: `+15`;
- низкий рейтинг при большом числе отзывов: `+10`.

Приоритеты:

- `0-29`: low;
- `30-59`: medium;
- `60+`: high.

## Пример сообщения

```text
Тема:
Clinic Good Smile: заметил пару проблем на сайте

Здравствуйте.

Я Алексей, Koilof. Посмотрел вашу компанию в manual и сайт good-smile.example.

Видно, что у компании уже есть база доверия: рейтинг 4.6 и 87 отзывов.

Заметил несколько моментов, которые могут мешать заявкам:
- не нашел заметной кнопки заявки или записи
- на главной странице не видно базовой мобильной адаптации

Это не критика ради критики. По опыту такие вещи часто снижают доверие и мешают клиенту быстро оставить заявку.

Можем помочь с этим аккуратно: поправить мобильную версию, заявки и контактные точки.

Если актуально, напишите, я пришлю 3-5 конкретных рекомендаций по вашему сайту.

Если неактуально, просто ответьте «не интересно», больше писать не будем.

С уважением,
Алексей
Koilof
```

## Безопасность отправки

Сообщение нельзя отправить, пока оно не получило `approved`.

Перед отправкой проверяется:

- статус `approved`;
- suppression list;
- уже отправленные касания этой компании;
- дневной email-лимит;
- наличие SMTP-настроек, если `DRY_RUN=false`.

Telegram в MVP не пытается писать произвольным пользователям первым. Публичный Telegram сохраняется как контакт, а отправка через Bot API намеренно пропускается, если нет разрешенного сценария связи.

## Make-команды

```bash
make up
make down
make migrate
make run
make test
```

## Тесты

```bash
pip install -e ".[dev]"
pytest
```

Покрыто:

- нормализация контактов;
- дедупликация компаний;
- website audit scoring;
- генерация сообщения;
- suppression list;
- approved-only sending.

