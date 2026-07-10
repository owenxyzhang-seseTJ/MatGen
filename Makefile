SHELL := /bin/zsh

.PHONY: install dev dev-web backend renderer build audit pycheck test

install:
	npm install

dev:
	npm run dev

dev-web:
	npm run dev:web

backend:
	cd backend && python3 -m uvicorn app.main:app --reload --port 8000

renderer:
	npm run dev:renderer

build:
	npm run build

audit:
	npm audit

pycheck:
	python3 -m compileall backend/app backend/tests

test:
	cd backend && python3 -m pytest tests -q
	python3 -m compileall backend/app backend/tests
	npm test
	npm run build
