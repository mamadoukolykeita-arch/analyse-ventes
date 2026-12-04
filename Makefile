PYTHON ?= .venv/bin/python

# Java 17/21 est requis par PySpark 4. On privilégie le JDK Homebrew.
JAVA17 := $(shell /usr/libexec/java_home -v 17 2>/dev/null)
JAVA_HOME ?= $(if $(JAVA17),$(JAVA17),/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home)
export JAVA_HOME
export PATH := $(JAVA_HOME)/bin:$(PATH)

.PHONY: install run test serve clean

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) src/analyse_ventes.py

test:
	$(PYTHON) -m pytest -q

serve:
	$(PYTHON) -m http.server 8765 --directory docs

presentation:
	$(PYTHON) src/generer_presentation.py

clean:
	rm -rf outputs/*.csv outputs/*.json outputs/*.png .pytest_cache
