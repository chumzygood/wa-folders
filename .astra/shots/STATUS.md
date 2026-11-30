# Responsive capture status

No viewport PNGs were produced in this run. The managed sandbox denied the loopback socket needed by the static server. Launching Google Chrome 156 directly, launching it through Playwright’s debugging pipe, and trying Chromium headless shell each terminated during browser startup with “shutdown: Operation not permitted.” There was no page frame to inspect.

From a checked-out copy with Google Chrome and Python Playwright, run `python3 .astra/render.py`. It starts a loopback-only static server, blocks nonlocal requests, checks document overflow, CTA size and mobile navigation, and captures the homepage, folder-tabs feature, Cooby comparison and folder-setup guide at 390 × 844 and 1280 × 800 into this directory. Review those eight images before release.
