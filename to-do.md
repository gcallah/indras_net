# To Do

The API runs on PythonAnywhere (PA) at https://indrasnetabm.pythonanywhere.com
(account IndrasNetABM), deployed by hand so far.

Add items as we think of them; delete them when they are done.

- **Retire `webapp/`.** The new model runner (`frontend/`, built to `run/`)
  replaces it; `TandonDevOps/IndraFrontend` is React Native, not for the web.
  Delete `webapp/` and its make targets, which should also clear most of the
  Dependabot alerts.
- **Point the runner at the PA API by default**, so visitors to the site can
  run models without starting a server (today they add
  `?api=https://indrasnetabm.pythonanywhere.com`).
- **Fix engine bugs the model ports turned up** (in `lib/`):
  - `Agent.get()` never returns its value.
  - `constrain_x`/`constrain_y` allow `width`/`height` themselves, one cell
    off the grid, when placing and moving agents. (Region corners rely on
    this: regions are half-open, so their far corner is one past the grid.)
  - `get_x_hood`, `get_y_hood` and `get_row_hood` don't centre on the agent.
  - `consec_place_members` starts every group at (0, 0).
  - Restoring a model from JSON fails: `Agent.from_json` reads an `action`
    key that `to_json` never writes, and `Model.__init__` takes no
    `serial_obj`.
  - `Model.to_json()` isn't plain JSON (it holds PropArgs and Agent objects);
    fmarket, height, coop and wolfram convert theirs, others rely on the
    API's encoder.
- **Minesweeper in the browser.** It needs a human player: a click endpoint,
  the count of adjacent bombs for each opened cell, and win/lose state in the
  model's JSON. Until then it isn't offered.
- **Scripted PA deploy, then CI/CD:** `deploy.sh` still targets the old
  `IndraABM` account by password. Rewrite it for IndrasNetABM (SSH key, host
  `pa-indras`): pull, `pip install -r requirements.txt`, reload through the PA
  API; add `make deploy`; later run it from the CI deploy job.
- **Clear the Dependabot alerts.** GitHub reports 317 (22 critical) on master,
  most likely from old lock files (`webapp/`, `old_setup/`, `docker/`). Delete
  what is no longer used, then update the rest.
- **More models from the NetLogo Models Library**
  (https://ccl.northwestern.edu/netlogo/models/), next simplest first:
  Termites, Heatbugs, Traffic Basic, Ethnocentrism, Daisyworld, Sugarscape,
  spatial Prisoner's Dilemma, Ants, Percolation, Slime. Write each from the
  idea (the library is CC BY-NC-SA) and credit the NetLogo model.
