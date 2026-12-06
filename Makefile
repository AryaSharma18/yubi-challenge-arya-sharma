.PHONY: run test docker
run:
	docker build -t bond-engine . && docker run --rm bond-engine
local:
	PYTHONPATH=src python -m bondengine.cli demo
web:
	PYTHONPATH=src python -m bondengine.web
test:
	PYTHONPATH=src python -m pytest -q
