.PHONY: check test verify studio audit
check:
	python3 -m compileall -q compiler studio.py
	chmod +x cminorcc
test: check
	python3 -m unittest discover -s tests -v
verify: check
	bash scripts/verify_m45.sh
	bash scripts/verify_m6.sh
	python3 scripts/release_audit.py
studio:
	python3 studio.py
audit:
	python3 scripts/release_audit.py
