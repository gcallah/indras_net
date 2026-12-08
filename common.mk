export PYLINT = flake8
export UTILS_DIR = $(INDRA_HOME)/utils
PYTHONFILES = $(shell ls *.py)
PYLINTFLAGS = --max-returns-amount=4 --max-parameters-amount=12 --max-function-length=40 --extend-ignore=E203
export user_type = test

FORCE:

tests: pytests lint

pytests: FORCE
	python3 -m pytest -v --cov=$(PKG) --cov-report=term tests

# test a python file:
%.py: FORCE
	$(PYLINT) $(PYLINTFLAGS) $@
	python3 -m pytest -v -s tests/test_$*.py

# our lint target
lint: $(patsubst %.py,%.pylint,$(PYTHONFILES))

%.pylint:
	$(PYLINT) $(PYLINTFLAGS) $*.py

docs:
	pydoc3 -w ./*.py
	python3 $(UTILS_DIR)/doc_indexer/indexer.py > index.html
	git add *.html

nocrud:
	-rm *~
	-rm *.log
	-rm *.out
	-rm .*swp
	-rm *.csv
	-rm $(TESTDIR)/*~
