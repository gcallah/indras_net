include common.mk

# Need to export as ENV var
export TEMPLATE_DIR = templates
export CSS_LOC = ../style.css

# Set up some variables for directories we'll use:
DOCKER_USER = gcallah
DOCKER_DIR = docker
REQ_DIR = .
REPO = indras_net
WEB_STATIC = static
MODELS_DIR = models
NB_DIR = notebooks
API_DIR = APIServer
LIB_DIR = lib
REG_DIR = db
CAP_DIR = capital
PYNBFILES = $(shell ls $(MODELS_DIR)/*.py)
PRO_DIR = profiler
# The app that runs the models through the API (frontend/, built to run/):
APP_SRC = frontend
APP_OUT = run
APP_FILES = $(shell find $(APP_SRC)/src -type f) $(APP_SRC)/index.html \
	$(APP_SRC)/vite.config.js $(APP_SRC)/package.json
PORT ?= 8000

REACT_TOP = webapp
REACT_BUILD = $(REACT_TOP)/build
REACT_PUBLIC = $(REACT_TOP)/public
REACT_SRC = $(REACT_TOP)/src
REACT_MAIN = webapp.html
PROFILE_SAVE_LOC = $(PRO_DIR)/profiles


PTML_DIR = html_src
INCS = $(TEMPLATE_DIR)/head.txt $(TEMPLATE_DIR)/logo.txt $(TEMPLATE_DIR)/menu.txt $(TEMPLATE_DIR)/footer.txt

HTMLFILES = $(shell ls $(PTML_DIR)/*.ptml | sed -e 's/.ptml/.html/' | sed -e 's/html_src\///')

local: $(HTMLFILES) $(INCS)

# the models page is built from the model catalogue; always rebuilt,
# since common.mk's %.py rule stops us listing the script as a prerequisite
$(PTML_DIR)/models.ptml: FORCE
	bin/models_page.py db/models.json db/model_groups.json > $@

# the picture shown when a link to the site is shared (Open Graph)
images/og-image.png: $(PTML_DIR)/og-image.html net-bg.jpg
	bin/og_image.sh $< $@

%.html: $(PTML_DIR)/%.ptml $(INCS)
		python3 $(UTILS_DIR)/html_checker.py $<
		$(UTILS_DIR)/html_include.awk <$< >$@


MODEL_REGISTRY = $(REG_DIR)/models
MODELJSON_FILES = $(shell ls $(MODELS_DIR)/*.py | sed -e 's/.py/_model.json/' | sed -e 's/$(MODELS_DIR)\//$(REG_DIR)\/models\//')
JSON_DESTINATION = $(MODEL_REGISTRY)/models.json

# create a pyinstrument profile
%.profile :
	python3 -m pyinstrument -o $(PROFILE_SAVE_LOC)/$*.txt -r text -t $(MODELS_DIR)/$*.py

# create a cProfile
%.cprofile :
	python3 -m cProfile -s filename -s tottime $(MODELS_DIR)/$*.py >> $(PROFILE_SAVE_LOC)/$@

notebooks: $(PYNBFILES)
	cd $(NB_DIR); $(MAKE) notebooks

$(MODEL_REGISTRY)/%_model.json: $(MODELS_DIR)/%.py
	python3 json_generator.py $< >$@

models.json: $(MODELJSON_FILES)
	python3 json_combiner.py $? --models_fp $(JSON_DESTINATION)

# Project virtual environment. Rebuilt when the requirements change.
# Use it with `source .venv/bin/activate`; APIServer/api.sh uses it on its own.
PYTHON ?= python3
VENV = .venv

venv: $(VENV)/bin/activate

$(VENV)/bin/activate: $(REQ_DIR)/requirements.txt $(REQ_DIR)/requirements-dev.txt
	$(PYTHON) -c 'import sys; sys.exit(sys.version_info < (3, 12) and "Python 3.12 or later is required")'
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -r $(REQ_DIR)/requirements-dev.txt
	touch $@

prod_pkgs: FORCE
	pip3 install -r $(REQ_DIR)/requirements.txt

dev_pkgs: FORCE
	pip3 install -r $(REQ_DIR)/requirements-dev.txt

submod_init: FORCE
	git submodule init $(UTILS_DIR)
	git submodule update $(UTILS_DIR)

dev_env: dev_pkgs submod_init
	./setup.sh INDRA_HOME
	@echo "   "
	# To enable debugging statements while running the models, set INDRA_DEBUG
	# environment variable to True. Deeper levels of debugging statements can be
	# enabled with INDRA_DEBUG2 and INDRA_DEBUG3 environment variables.

prod_env: prod_pkgs
	./setup.sh INDRA_HOME

# build tags file for vim:
tags: FORCE
	ctags --recurse .
	git add tags

submod_update:
	cd utils; git pull origin master

# Run the API server locally; `make api PORT=8001` picks another port.
api: FORCE
	PORT=$(PORT) APIServer/api.sh

# Build the model-running app into run/, which GitHub Pages serves:
app: $(APP_OUT)/index.html

$(APP_OUT)/index.html: $(APP_FILES) $(APP_SRC)/node_modules
	cd $(APP_SRC); npm run build

$(APP_SRC)/node_modules: $(APP_SRC)/package-lock.json
	cd $(APP_SRC); npm ci
	touch $@

# Work on the app with live reloading (http://localhost:5173):
app_dev: $(APP_SRC)/node_modules
	cd $(APP_SRC); npm run dev

# Install the React webapp's dependencies:
setup_react: FORCE
	cd $(REACT_TOP); npm install

# Build react files to generate static assets (HTML, CSS, JS)
webapp: $(REACT_PUBLIC)/$(REACT_MAIN)

$(REACT_PUBLIC)/$(REACT_MAIN): $(REACT_FILES)
	- cd $(REACT_TOP); npm run build
	mv $(REACT_BUILD)/index.html $(REACT_BUILD)/$(REACT_MAIN)
	cp -r $(REACT_BUILD)/* .

# run tests, build the web pages, then commit all and push
# add notebooks back in as target once debugged!
prod: local all_tests
	- git commit -a
	git push origin master

# call this target all_tests to avoid collision with target
# in common.mk
all_tests: FORCE
	$(MAKE) --directory=$(MODELS_DIR) tests PKG=$(MODELS_DIR)
	$(MAKE) --directory=$(LIB_DIR) tests PKG=$(LIB_DIR)
	$(MAKE) --directory=$(API_DIR) tests PKG=$(API_DIR)
	$(MAKE) --directory=$(CAP_DIR) tests PKG=$(CAP_DIR)
	$(MAKE) --directory=$(REG_DIR) tests PKG=$(REG_DIR)
	# put this back in once working:
	# $(MAKE) --directory=$(EPI_DIR) tests

jstests: FORCE
	cd $(REACT_TOP); $(MAKE) tests

dockertests:
	docker build -t $(DOCKER_USER)/$(REPO) -f $(DOCKER_DIR)/Dockerfile .

yaml_test:
	# validate our yaml:
	yamllint .github/workflows

# dev container has dev tools
dev_container: $(DOCKER_DIR)/Dockerfile $(REQ_DIR)/requirements.txt $(REQ_DIR)/requirements-dev.txt
	docker build -t $(DOCKER_USER)/$(REPO)-dev -f $(DOCKER_DIR)/Dockerfile .

# prod container has only what's needed to run
prod_container: $(DOCKER_DIR)/Deployable $(REQ_DIR)/requirements.txt
	docker system prune -f
	docker build -t $(DOCKER_USER)/$(REPO) --no-cache --build-arg repo=$(REPO) -f $(DOCKER_DIR)/Deployable .

# deploy master to PythonAnywhere (see deploy.sh); CI runs this after the
# tests pass on a push to master
deploy: FORCE
	./deploy.sh

# deploy prod containerr
deploy_container: prod_container
	docker push $(DOCKER_USER)/$(REPO):latest

docs: FORCE  # make sure we don't run this in top level!
	echo "Don't run docs in top level makefile: use all_docs."

# extract docstrings from the code
all_docs:
	$(MAKE) --directory=$(MODELS_DIR) docs
	$(MAKE) --directory=$(LIB_DIR) docs
	$(MAKE) --directory=$(REG_DIR) docs
	$(MAKE) --directory=$(API_DIR) docs
	$(MAKE) --directory=$(CAP_DIR) docs

# Build the webapp react docker image
webapp-image:
	docker build -f webapp/Dockerfile.dev -t gcallah/indras_webapp webapp

.PHONY: pydoc
