# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
.PHONY: install test download prepare features research simulate plots reproduce

install:
	python -m pip install -e ".[dev]"

test:
	pytest --cov=oflow --cov-branch --cov-report=term-missing

download:
	oflow download

prepare:
	oflow prepare

features:
	oflow features

research:
	oflow research

simulate:
	oflow simulate

plots:
	oflow plots

reproduce: download
	python scripts/run_full_study.py
