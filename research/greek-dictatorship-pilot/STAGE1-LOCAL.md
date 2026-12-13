# Atlas of Power — Greek dictatorship pilot, Stage 1

## Current scope
The new home is the default entry point in index.html. All 1,871 existing evidence rows are retained. The eight dashboard sections open the existing research tools; profiles, economic analysis and international research are early-stage entry points, not complete modules. Five historical period buttons apply an actual date filter. No public deployment is configured by this change.

## Local development (authorized repository access)
If the repository is already cloned, use a dedicated worktree or checkout of greek-dictatorship-pilot, rather than a second independent repository. Do not switch a dirty checkout or discard local changes.

For a new clone in a terminal:

    git clone --branch greek-dictatorship-pilot --single-branch https://github.com/babis96/Atlas-of-Power.git Atlas-Dictatorship

Open research/greek-dictatorship-pilot/index.html directly in a modern browser. This self-contained file does not require a web server or API keys. If local navigation is restricted, use the existing Python interpreter and a localhost-only static server from the pilot directory:

    python -m http.server 8765 --bind 127.0.0.1

Then open http://127.0.0.1:8765/index.html. Do not expose the server on a public interface.

## QA
Run the full browser regression in an authorized checkout with an existing Playwright installation and Chromium:

    python research/greek-dictatorship-pilot/stage1_browser_qa.py

Set CHROMIUM_EXECUTABLE to an existing Chromium/Chrome executable if Playwright's browser is unavailable. The test uses in-memory HTML and offline Chromium at 360, 768 and 1280 pixels. It does not install dependencies or trigger CI. Old TB scripts assume the pre-dashboard initial screen and are historical; use the new Stage 1 script for this version.

## Suggested next milestone
Build proper section-specific profile/office views, then distinct economic/international views. Keep identities unresolved unless supported by evidence. Keep changes confined to greek-dictatorship-pilot and avoid competing writes from different agents. Do not alter main or the Atlas Worker.
