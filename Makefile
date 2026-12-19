PYTHON ?= python3
JOBS ?= 4
.PHONY: hashes short test verify lower-quick lower-verify lower-test site lines compare stage case
hashes:
	$(PYTHON) -B tools/integrity.py
short:
	$(PYTHON) -B tools/short.py
test: hashes short
	$(PYTHON) -B tests/test_rules.py
verify:
	JOBS=$(JOBS) $(PYTHON) -B tools/verify.py
lower-quick:
	$(PYTHON) -B lower/verify.py --download --quick
lower-verify:
	$(PYTHON) -B lower/verify.py --download --jobs $(JOBS)
lower-test:
	cd lower && sh build_all.sh
	cd lower && $(PYTHON) -B -m unittest discover -q -p 'test_*.py'
	cd lower && $(PYTHON) -B h9_test_foul_reuse.py
	cd lower && $(PYTHON) -B construct.py demo
site:
	sh viewer/build.sh
lines:
	cd viewer && $(PYTHON) -B tests.py --lines
compare:
	cd viewer && $(PYTHON) -B tests.py --cross
case:
	cd viewer && $(PYTHON) -B tests.py --case
	$(PYTHON) -B tools/check_case.py
stage:
	$(PYTHON) -B tools/stage.py
