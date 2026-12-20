.PHONY: install test lint format run docker

install:
	python -m pip install "pytest>=7.4,<9" -r requirements-dev.txt
	python -m pip install -e .

test:
	python -m pytest -q

lint:
	ruff check .
	ruff format --check .

format:
	ruff check --fix .
	ruff format .

run:
	civicbridge --help

docker:
	docker build -t multilingual-service-request-routing .
	docker run --rm multilingual-service-request-routing
