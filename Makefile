PYTHON ?= python3
JOBS ?= 4
.PHONY: hashes short test verify site lines compare stage
hashes:
	$(PYTHON) -B tools/integrity.py
short:
	$(PYTHON) -B tools/short.py
test: hashes short
	$(PYTHON) -B tests/test_rules.py
verify:
	JOBS=$(JOBS) $(PYTHON) -B tools/verify.py
site:
	sh viewer/build.sh
lines:
	cd viewer && $(PYTHON) -B tests.py --lines
compare:
	cd viewer && $(PYTHON) -B tests.py --cross
stage:
	$(PYTHON) -B tools/stage.py
