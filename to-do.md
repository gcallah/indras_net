# To Do

Current focus: improving Indra locally. Deployment to PythonAnywhere (PA) is on hold.

Add items as we think of them; delete them when they are done.

- **Give the project a lasting Python virtual environment, built by make**
  (e.g. `make venv`). The local API server currently runs from a temporary
  environment in a session scratch folder that can be wiped.
- **Point the webapp at the local API server.** `webapp/src/config.js` still
  uses the PA address, so the frontend can't talk to a locally running server.
- **Update the webapp's npm dependencies.** They date from early 2021 and
  probably won't install on current Node.
- **Get the inactive models running.** 8 of the 12 models the API server
  lists are marked inactive.
- **Port the remaining v2 models to v3:** bacteria, coop, flocking, fmarket,
  height, sandpile and wolfram (in `v2models/`), and finish the half-done
  `v2models/panic.py`, which doesn't load.
- **Decide what to do with the PA deploy job** in
  `.github/workflows/ci.yml`: it will fail on every push to master until the
  PA secrets are set. Option: make it run only when started by hand.
