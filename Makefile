SHELL := /bin/zsh

.PHONY: install dev dev-web backend renderer build audit pycheck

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
	PYTHONPYCACHEPREFIX=/private/tmp/matgen-pycache python3 -m py_compile \
		backend/app/main.py \
		backend/app/services/urania_planner.py \
		backend/app/services/model_router.py \
		backend/app/services/structure_parser.py \
		backend/app/tools/__init__.py \
		backend/app/tools/compute_workflows.py \
		backend/app/tools/ssh_tools.py \
		backend/app/services/ssh/host_manager.py \
		backend/app/services/ssh/pool.py \
		backend/app/services/ssh/hpc_tools.py
