# Rebuild everything that comes from the published tables.
# With the source workbooks: make tables RX=prescriptions.xlsx VISITS=visits.xlsx
.PHONY: all tables analysis sql dashboard test

all: analysis dashboard test

tables:
	python src/aggregate.py "$(RX)"
	python src/visits.py "$(VISITS)"

analysis:
	python src/analysis.py

sql:
	python src/run_sql.py

dashboard:
	python src/build_dashboard.py

test:
	ruff check src tests
	python -m pytest -q
