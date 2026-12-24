# knuckledown.app

The KnuckleDown website: one page, in the look and moves of the KnuckleDown Sessions iPad app.

The front screen is the Sessions board. Each row opens a part of the page. A venue, or an office postcode, opens at
book.knuckledown.app, which lives in the `kd-book` repository.

| Files | Where they are kept |
|---|---|
| `index.html`, `404.html`, `site.css`, `site.js`, `motion/site.js`, `logo.png`, `card.jpg`, `CNAME` | here |
| `look.css`, `venues.js`, `sessions-config.js`, `icon-180.png`, `fonts/`, `motion/stage.js`, `motion/screens.css`, `stamp.py` | `kd-hud`. Change them there, then copy them here and into `kd-book` |

There is no visitor tracking and there are no cookies. The page works without scripts, and without the motion files.

GitHub Pages serves `main` at knuckledown.app, so a merge puts it live. After changing a script or a style, run
`python3 stamp.py`: it gives every page the exact files it was tested with.

Try it with sample data: serve this folder and open `index.html?demo=1`.
Check it, with Python Playwright: `python3 -m unittest discover -s tests -p "*.py"`.
