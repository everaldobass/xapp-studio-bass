.PHONY: run test lint deb check-env install-dev clean

PYTHON ?= python3
SRC_DIR := usr/lib/xapp-studio-bass

run:
	$(PYTHON) usr/bin/xapp-studio-bass

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

deb:
	dpkg-buildpackage -us -uc

check-env:
	$(PYTHON) scripts/check-env.py

install-dev:
	$(PYTHON) scripts/install-dev.sh

clean:
	rm -rf usr/share/locale debian/xapp-studio-bass debian/*substvars \
		debian/*debhelper* debian/files *.deb *.changes *.buildinfo \
		__pycache__ .pytest_cache .ruff_cache .venv
