.PHONY: help demo test doctor serve init clean

help:
	@echo "make demo    - run the whole workplace offline"
	@echo "make test    - run the offline test suite"
	@echo "make doctor  - 14-point self check"
	@echo "make serve   - dashboard at http://127.0.0.1:8765"
	@echo "make init    - the onboarding interview"

demo:
	python3 agency.py demo

test:
	python3 agency.py test

doctor:
	python3 agency.py doctor

serve:
	python3 agency.py serve

init:
	python3 agency.py init
