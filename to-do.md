# To Do

Current focus: improving Indra locally. Deployment to PythonAnywhere (PA) is on hold.

Add items as we think of them; delete them when they are done.

- **Retire `webapp/`.** The new model runner (`frontend/`, built to `run/`)
  replaces it; `TandonDevOps/IndraFrontend` is React Native, not for the web.
  Delete `webapp/` and its make targets, which should also clear most of the
  Dependabot alerts.
- **Host the API somewhere public**, so visitors to the site can run models
  without starting a server. Until then the runner needs `make api` on the
  visitor's own machine.
- **Fix engine bugs the model ports turned up** (in `lib/`):
  - `Agent.get()` never returns its value.
  - `constrain_x`/`constrain_y` allow `width`/`height` themselves, one cell
    off the grid, when placing and moving agents. (Region corners rely on
    this: regions are half-open, so their far corner is one past the grid.)
  - `get_x_hood`, `get_y_hood` and `get_row_hood` don't centre on the agent.
- Fix Predator and Prey (wolfsheep), which was broken before the neighbourhood
  fix and is broken differently after it: wolves eat any neighbour, wolves
  included; `Agent.die()` leaves the body on the grid and in the counts, so
  the grid fills up; and wolves multiply without limit once they eat only
  sheep. Since the fix, sheep drop to a handful within a few periods.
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
- **PA deploy:** the deploy job in `.github/workflows/ci.yml` now runs only
  when started by hand. Before using it, set the `PA_PASSWORD` and
  `PA_API_TOKEN` secrets; once PA is back in the plan, decide whether it should
  run on every push again.
- **Clear the Dependabot alerts.** GitHub reports 317 (22 critical) on master,
  most likely from old lock files (`webapp/`, `old_setup/`, `docker/`). Delete
  what is no longer used, then update the rest.
