# To Do

Current focus: improving Indra locally. Deployment to PythonAnywhere (PA) is on hold.

Add items as we think of them; delete them when they are done.

- **Choose a frontend.** `TandonDevOps/IndraFrontend` (last changed December
  2021) is newer than this repo's `webapp/` (February 2021). Pick one and
  bring it here if it's the Tandon one. Then:
  - point it at the local API server (`webapp/src/config.js` uses the PA
    address);
  - update its npm dependencies, which probably won't install on current Node.
- **List the unlisted models.** `models/` has sandpile, minesweeper, party and
  paths, but `db/models.json` doesn't list them, so the API server doesn't
  offer them.
- **Get the inactive models running.** Game of Life is marked inactive.
  Bacteria and Financial Market Cycles are listed but have no v3 code.
- **Port the remaining v2 models to v3:** bacteria, coop, flocking, fmarket,
  height and wolfram (in `v2models/`).
- **PA deploy:** the deploy job in `.github/workflows/ci.yml` now runs only
  when started by hand. Before using it, set the `PA_PASSWORD` and
  `PA_API_TOKEN` secrets; once PA is back in the plan, decide whether it should
  run on every push again.
- **Clear the Dependabot alerts.** GitHub reports 317 (22 critical) on master,
  most likely from old lock files (`webapp/`, `old_setup/`, `docker/`). Delete
  what is no longer used, then update the rest.
