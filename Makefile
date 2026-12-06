.PHONY: install run test benchmark load-test

LOAD_REQUESTS ?= 6
LOAD_CONCURRENCY ?= 2

install:
	python scripts/dev.py install

run:
	python scripts/dev.py run

test:
	python scripts/dev.py test

benchmark:
	python scripts/dev.py benchmark

load-test:
	python scripts/dev.py load-test --requests $(LOAD_REQUESTS) --concurrency $(LOAD_CONCURRENCY)
