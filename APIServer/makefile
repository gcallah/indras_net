PYLINT = flake8
PYLINTFLAGS = --exclude=interactive.py,__main__.py
PYTHONFILES = $(shell ls *.py)

FORCE:

tests: pytests lint

lint: $(patsubst %.py,%.pylint,$(PYTHONFILES))

pytests: FORCE
	./pytests.sh

tests: pytests lint

# test a python file:
%.py: FORCE
	$(PYLINT) $(PYLINTFLAGS) $@
	python3 -m pytest -s tests/test_$*.py

%.pylint:
	$(PYLINT) $(PYLINTFLAGS) $*.py

