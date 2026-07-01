# Koilof Lead Finder

**Koilof Lead Finder** — MVP-система для этичного поиска B2B-лидов, аудита сайтов, скоринга приоритета и подготовки персональных сообщений с обязательным ручным подтверждением перед отправкой.

Проект помогает находить компании, проверять их сайт на базовые проблемы, оценивать коммерческий потенциал обращения и готовить аккуратное персональное сообщение от Koilof.

---

## Кратко о проекте

Koilof Lead Finder создан как внутренний инструмент для аккуратной работы с потенциальными клиентами. Система не занимается агрессивным скрейпингом, не обходит защиты карт и не отправляет массовые сообщения без контроля человека.

Основной сценарий:

1. Компания добавляется вручную, через CSV или официальный API-провайдер.
2. Система нормализует контакты и убирает дубли.
3. Проводится быстрый аудит сайта компании.
4. Рассчитывается приоритет лида.
5. Генерируется персональное сообщение.
6. Сообщение отправляется только после ручного подтверждения.

---

## Возможности

- ручное добавление компаний через веб-интерфейс;
- импорт лидов из CSV;
- интеграция с официальными API-провайдерами карт: 2GIS и Яндекс Карты;
- нормализация телефонов, email, Telegram и URL;
- дедупликация компаний по телефону, сайту, адресу и внешнему ID;
- аудит сайта компании;
- скоринг лида по найденным проблемам;
- генерация персонального email-сообщения;
- очередь сообщений со статусами;
- ручное редактирование текста перед отправкой;
- обязательное подтверждение перед отправкой;
- suppression list: список компаний, которым нельзя писать;
- dry-run режим для безопасной проверки;
- дневной лимит отправки email;
- REST API и HTML-панель управления;
- CLI-команды для импорта, аудита, скоринга и отправки;
- тесты для ключевой бизнес-логики.

---

## Что проверяет аудит сайта

Сервис делает быструю проверку главной страницы сайта и фиксирует базовые проблемы:

- сайт отсутствует;
- сайт не открывается;
- нет HTTPS;
- нет viewport meta для мобильной адаптации;
- пустой или слабый `title`;
- отсутствует `meta description`;
- отсутствует понятный `H1`;
- не найдены контакты;
- не найдена заметная CTA-кнопка;
- медленная загрузка страницы;
- признаки устаревшей CMS или старой сборки.

Аудит не является полноценным SEO-краулингом. Это быстрый первичный фильтр, который помогает понять, кому действительно есть смысл написать.

---

## Скоринг лидов

После аудита система присваивает компании балл и приоритет.

| Балл | Приоритет | Значение |
|---:|---|---|
| 0–29 | `low` | слабый повод для обращения |
| 30–59 | `medium` | есть заметные проблемы |
| 60+ | `high` | высокий потенциал обращения |

Примеры факторов, которые увеличивают балл:

- нет сайта;
- сайт не открывается;
- сайт без HTTPS;
- нет мобильной адаптации;
- нет контактов или CTA;
- слабая SEO-база;
- медленная загрузка;
- признаки устаревшей CMS.

---

## Безопасная отправка сообщений

В проекте заложена логика безопасного outreach-процесса:

- сообщение нельзя отправить без статуса `approved`;
- перед отправкой проверяется suppression list;
- повторное касание уже отправленной компании блокируется;
- работает дневной лимит отправки email;
- есть `DRY_RUN=true` для проверки без реальной отправки;
- в режиме проверки письмо можно отправлять на внутренний review-email, а не напрямую клиенту.

Telegram в текущем MVP не используется для первого холодного сообщения. Публичный Telegram сохраняется как контакт, но отправка через Bot API намеренно ограничена.

---

## Технологии

- **Python 3.12**
- **FastAPI**
- **SQLAlchemy**
- **Alembic**
- **PostgreSQL**
- **Redis**
- **Jinja2**
- **BeautifulSoup4**
- **HTTPX**
- **Pydantic / Pydantic Settings**
- **Uvicorn**
- **Pytest**
- **Docker / Docker Compose**

---

## Структура проекта

```text
koilof-lead-finder/
├── alembic/                    # миграции базы данных
├── app/
│   ├── api/                    # REST API endpoints
│   ├── core/                   # конфигурация и логирование
│   ├── db/                     # подключение к базе данных
│   ├── models/                 # SQLAlchemy-модели
│   ├── schemas/                # Pydantic-схемы
│   ├── services/               # бизнес-логика
│   │   ├── audit.py            # аудит сайта
│   │   ├── scoring.py          # скоринг лида
│   │   ├── search_service.py   # сохранение и дедупликация компаний
│   │   ├── message_generation.py
│   │   ├── sending.py
│   │   └── search_providers/   # CSV, 2GIS, Yandex adapters
│   ├── static/                 # CSS
│   ├── templates/              # HTML-интерфейс
│   ├── main.py                 # FastAPI-приложение
│   └── __main__.py             # CLI-команды
├── examples/                   # примеры CSV-импорта
├── tests/                      # тесты
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml
└── README.md
```

---

## Быстрый запуск через Docker

Скопируйте пример переменных окружения:

```bash
cp .env.example .env
```

Запустите контейнеры:

```bash
make up
```

Примените миграции:

```bash
docker compose exec app alembic upgrade head
```

После запуска будут доступны:

- веб-интерфейс: `http://localhost:8000`
- API-документация: `http://localhost:8000/docs`

---

## Локальный запуск без Docker

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Для Windows активация окружения:

```powershell
.venv\Scripts\activate
```

---

## Настройка `.env`

Основные переменные окружения:

```env
APP_ENV=local
APP_HOST=0.0.0.0
APP_PORT=8000
APP_SECRET_KEY=change-me

DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/koilof_leads
REDIS_URL=redis://localhost:6379/0

YANDEX_MAPS_API_KEY=
TWOGIS_API_KEY=

OPENAI_API_KEY=
LLM_PROVIDER=template
LLM_MODEL=

SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_FROM_NAME=Koilof
OUTREACH_REVIEW_EMAIL=
OUTREACH_REVIEW_MODE=true

TELEGRAM_BOT_TOKEN=

DAILY_EMAIL_LIMIT=30
SEND_DELAY_SECONDS=120
DRY_RUN=true
```

По умолчанию проект работает в безопасном режиме `DRY_RUN=true`.

---

## CSV-импорт

Пример файла находится в:

```text
examples/manual_import.csv
```

Формат CSV:

```csv
name,city,category,address,phone,email,telegram,website_url,rating,reviews_count,source_external_id
Clinic Good Smile,Москва,стоматология,"ул. Лесная, 10","+7 (999) 111-22-33",hello@good-smile.example,@goodsmile,good-smile.example,4.6,87,manual-001
```

Команда импорта:

```bash
python -m app import-csv --path examples/manual_import.csv --city "Москва" --category "стоматология"
```

---

## CLI-команды

Создать таблицы без Alembic для локальной проверки:

```bash
python -m app init-db
```

Поиск через официальный API-провайдер:

```bash
python -m app search --city "Москва" --category "стоматология" --source "2gis" --limit 50
```

Импорт CSV:

```bash
python -m app import-csv --path examples/manual_import.csv --city "Москва" --category "стоматология"
```

Аудит компании:

```bash
python -m app audit --company-id 1
```

Скоринг компании:

```bash
python -m app score --company-id 1
```

Генерация сообщения:

```bash
python -m app generate-message --company-id 1 --channel email
```

Подтверждение сообщения:

```bash
python -m app approve --message-id 1
```

Отправка подтверждённых сообщений:

```bash
python -m app send-approved --limit 10
```

---

## REST API

Основные endpoints:

```text
POST   /search
POST   /companies
GET    /companies
GET    /companies/{id}
POST   /companies/{id}/audit
POST   /companies/{id}/score
POST   /companies/{id}/generate-message
PATCH  /messages/{id}
POST   /messages/{id}/approve
POST   /messages/{id}/send
POST   /companies/{id}/suppress
GET    /dashboard/stats
```

Документация FastAPI доступна после запуска по адресу:

```text
http://localhost:8000/docs
```

---

## Веб-интерфейс

В проекте есть простой HTML-интерфейс:

- `/` — панель с общей статистикой;
- `/ui/search` — ручное добавление компании;
- `/ui/companies` — список компаний;
- `/ui/companies/{id}` — карточка компании, аудит, скоринг, сообщения;
- `/ui/messages` — очередь сообщений и статусы отправки;
- `/docs` — OpenAPI-документация.

---

## Make-команды

```bash
make up       # запустить Docker Compose
make down     # остановить контейнеры
make migrate  # применить миграции
make run      # локальный запуск Uvicorn
make test     # запустить тесты
make shell    # CLI-точка входа python -m app
```

---

## Тесты

Установка dev-зависимостей:

```bash
pip install -e ".[dev]"
```

Запуск тестов:

```bash
pytest
```

Покрытая логика:

- нормализация контактов;
- дедупликация компаний;
- аудит сайта;
- скоринг приоритета;
- генерация сообщения;
- запрет отправки без подтверждения;
- suppression list.

---

## Важные правила перед публикацией на GitHub

Перед пушем в репозиторий не загружайте служебные и локальные файлы:

```text
.env
.venv/
local.db
.pytest_cache/
__pycache__/
*.log
*.egg-info/
```

В проекте уже есть `.gitignore`, но перед публикацией всё равно стоит проверить список файлов командой:

```bash
git status
```

Секретные ключи, токены, пароли SMTP и API-ключи должны храниться только в `.env`, а в репозиторий должен попадать только `.env.example`.

---

## Статус проекта

Текущий статус: **MVP / internal tool**.

Проект уже содержит базовую рабочую архитектуру: веб-интерфейс, API, CLI, миграции, модели, аудит, скоринг, генерацию сообщений и безопасную очередь отправки.

---

## Roadmap

Возможные следующие шаги:

- полноценная авторизация в админке;
- роли пользователей;
- расширенный аудит сайта;
- интеграция PageSpeed API;
- расширение AI-генерации сообщений;
- история правок сообщений;
- сегментация лидов по нишам;
- экспорт отчётов;
- улучшение UI;
- фоновая очередь задач для аудита и отправки;
- защита от повторных касаний по домену и контактам.

---

## Автор

**Koilof**  
Разработка сайтов, автоматизация и AI-инструменты для бизнеса.
