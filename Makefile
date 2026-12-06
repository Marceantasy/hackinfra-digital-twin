# Atajos del proyecto. `make` sin argumentos muestra la ayuda.
PYTHON ?= python3
VENV   ?= .venv
PY     := $(VENV)/bin/python

.PHONY: help demo demo-recorte demo-mock api test sweep mocks clean

help: ## Muestra esta ayuda
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

demo: ## Levanta todo desde cero: venv + deps + API (red real) + frontend
	@PYTHON=$(PYTHON) VENV=$(VENV) bash scripts/demo.sh

demo-recorte: ## Igual que demo, con el recorte de Irarrázaval (data/demo, decisión 0016): mapa más chico
	@PYTHON=$(PYTHON) VENV=$(VENV) bash scripts/demo.sh --recorte

demo-mock: ## Igual que demo, pero con la red mock (data/mock)
	@PYTHON=$(PYTHON) VENV=$(VENV) bash scripts/demo.sh --mock

api: ## Solo la API (sin frontend)
	@PYTHON=$(PYTHON) VENV=$(VENV) bash scripts/demo.sh --no-app

$(PY): requirements.txt
	@test -x $(PY) || $(PYTHON) -m venv $(VENV)
	@$(VENV)/bin/pip install -q -r requirements.txt
	@touch $(PY)

test: $(PY) ## Corre los tests
	@$(PY) -m pytest -q

sweep: $(PY) ## Barrido demanda × estrategia → research/ (~2 min)
	@$(PY) -m sim.sweep --data data

mocks: $(PY) ## Regenera los datos mock del contrato 0006
	@$(PY) data/mock/make_mocks.py

clean: ## Borra el venv y los outputs generados (no toca data/ ni research/)
	rm -rf $(VENV) outputs/*.jsonl app/node_modules
