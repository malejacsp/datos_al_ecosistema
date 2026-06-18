.DEFAULT_GOAL := help
DOCKER_COMPOSE := docker compose
EXEC := $(DOCKER_COMPOSE) exec web

.PHONY: help
help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Contenedores ──────────────────────────────────────────────────────────────

.PHONY: up
up: ## Levantar todos los contenedores en background
	$(DOCKER_COMPOSE) up -d

.PHONY: down
down: ## Detener y eliminar contenedores
	$(DOCKER_COMPOSE) down

.PHONY: build
build: ## Reconstruir la imagen web
	$(DOCKER_COMPOSE) build web

.PHONY: rebuild
rebuild: ## Reconstruir sin caché y levantar
	$(DOCKER_COMPOSE) build --no-cache web
	$(DOCKER_COMPOSE) up -d

.PHONY: restart
restart: ## Reiniciar el contenedor web
	$(DOCKER_COMPOSE) restart web

.PHONY: ps
ps: ## Ver estado de los contenedores
	$(DOCKER_COMPOSE) ps

.PHONY: logs
logs: ## Seguir logs de todos los servicios (Ctrl+C para salir)
	$(DOCKER_COMPOSE) logs -f

.PHONY: logs-web
logs-web: ## Seguir logs solo del servicio web
	$(DOCKER_COMPOSE) logs -f web

.PHONY: logs-db
logs-db: ## Seguir logs solo de la base de datos
	$(DOCKER_COMPOSE) logs -f db

# ── Django ────────────────────────────────────────────────────────────────────

.PHONY: migrate
migrate: ## Aplicar migraciones pendientes
	$(EXEC) python manage.py migrate

.PHONY: makemigrations
makemigrations: ## Generar migraciones (uso: make makemigrations app=nombre)
	$(EXEC) python manage.py makemigrations $(app)

.PHONY: showmigrations
showmigrations: ## Listar estado de todas las migraciones
	$(EXEC) python manage.py showmigrations

.PHONY: superuser
superuser: ## Crear superusuario de Django
	$(EXEC) python manage.py createsuperuser

.PHONY: shell
shell: ## Abrir Django shell (con ipython si está disponible)
	$(EXEC) python manage.py shell

.PHONY: dbshell
dbshell: ## Abrir psql conectado a la base de datos
	$(EXEC) python manage.py dbshell

.PHONY: collectstatic
collectstatic: ## Recolectar archivos estáticos
	$(EXEC) python manage.py collectstatic --noinput

.PHONY: startapp
startapp: ## Crear nueva app Django (uso: make startapp name=nombre)
	$(EXEC) python manage.py startapp $(name)

# ── Tests ─────────────────────────────────────────────────────────────────────

.PHONY: test
test: ## Correr todos los tests
	$(EXEC) python manage.py test

.PHONY: test-app
test-app: ## Correr tests de una app específica (uso: make test-app app=nombre)
	$(EXEC) python manage.py test $(app)

# ── Base de datos ─────────────────────────────────────────────────────────────

.PHONY: dump
dump: ## Exportar datos a fixtures/db.json
	mkdir -p fixtures
	$(EXEC) python manage.py dumpdata --indent 2 --output /app/fixtures/db.json

.PHONY: load
load: ## Importar datos desde fixtures/db.json
	$(EXEC) python manage.py loaddata fixtures/db.json

.PHONY: reset-db
reset-db: ## CUIDADO: eliminar volumen de postgres y recrear la BD
	$(DOCKER_COMPOSE) down -v
	$(DOCKER_COMPOSE) up -d
	@echo "Esperando que la BD esté lista..."
	@sleep 5
	$(EXEC) python manage.py migrate

# ── Modelo ML ────────────────────────────────────────────────────────────────

.PHONY: train-model
train-model: ## Entrenar y guardar el modelo XGBoost en ml_models/
	$(EXEC) python manage.py train_model

.PHONY: reload-model
reload-model: ## Forzar recarga del modelo en memoria sin reiniciar el servidor
	$(EXEC) python -c "from apps.predictor.providers import ModelProvider; ModelProvider.reset(); ModelProvider.get_model(); print('Modelo recargado')"

# ── Bash ──────────────────────────────────────────────────────────────────────

.PHONY: bash
bash: ## Abrir bash en el contenedor web
	$(EXEC) bash

.PHONY: bash-db
bash-db: ## Abrir bash en el contenedor de postgres
	$(DOCKER_COMPOSE) exec db bash
