# To Do

Current focus: improving Indra locally. Deployment to PythonAnywhere (PA) is on hold.

Add items as we think of them; delete them when they are done.

- **Redesign the home page** (`html_src/index.ptml`), now that the PUCK site
  links to Indra.
- **Point PUCK's links at this site.** PUCK links to
  `tandondevops.github.io/IndraABM/` (`index.html` and `capital/money.html`).
  Once this repo's site is ready, switch those links to
  `gcallah.github.io/indras_net/`.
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
- **Decide what to do with the PA deploy job** in
  `.github/workflows/ci.yml`: it will fail on every push to master until the
  PA secrets are set. Option: make it run only when started by hand.
