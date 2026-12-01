.PHONY: up down extract run test psql

up:        ## start PostgreSQL in Docker and wait until it is ready
	docker compose up -d --wait

down:      ## stop PostgreSQL and delete its data
	docker compose down -v

extract:   ## download this week's snapshot into data/raw/
	uv run python -m pipeline.extract

run:       ## load every snapshot, transform, run checks, write the report
	uv run python -m pipeline.run

test:      ## run the test suite against a separate test database
	uv run pytest -q

psql:      ## open a SQL shell in the database
	docker compose exec db psql -U rvd -d rvd
