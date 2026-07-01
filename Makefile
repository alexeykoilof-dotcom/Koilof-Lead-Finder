.PHONY: up down migrate run test shell

up:
	docker compose up --build

down:
	docker compose down

migrate:
	alembic upgrade head

run:
	uvicorn app.main:app --reload

test:
	pytest

shell:
	python -m app

