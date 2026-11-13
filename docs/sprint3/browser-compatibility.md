# Browser compatibility (SRS-Q-013)

Sprint 2 feedback correction 4 of 12 (Grade 2-5, section 4.4 requirements 002/003/004, -5; parent TRIVIA-45).
The professor asked for one compatibility requirement listing Chrome, Firefox and Edge instead of three separate
nonfunctional requirements.

## Requirement

> **SRS-Q-013** [essential][build] The system shall work in Google Chrome, Mozilla Firefox and Microsoft Edge, each at
> the latest stable release available on the test date, on Windows 11 with a browser window of at least 1280×720
> pixels. A browser passes when every item of the browser compatibility checklist BC-1 to BC-7 passes in that branded
> browser, meaning the pages, content and controls display and a quiz can be created, published, found, played to the
> results screen and reviewed, and an account can be registered and used to sign in, without errors. The browser name,
> exact version, operating system and test date shall be recorded with each result. The requirement is met only when
> all three browsers pass. Results from Playwright's bundled Chromium, Firefox and WebKit engines are regression
> evidence only and do not count as Chrome, Firefox or Edge results.

Cumulative submission: `docs/sprint3/Trivia_Game_Document_Updated.docx`, section 4.4 (requirement), 4.5 (change
row), 6.6.1 (architecture mapping), 7.10 (traceability) and 7.12 (results).

### Retired IDs

| Retired ID | Was | Now covered by |
|---|---|---|
| SRS-Q-002 | Renders correctly in latest stable Chrome | SRS-Q-013 |
| SRS-Q-003 | Renders correctly in latest stable Firefox | SRS-Q-013 |
| SRS-Q-004 | Renders correctly in latest stable Edge | SRS-Q-013 |

The retired IDs stay in section 4.4 as stubs pointing to SRS-Q-013 and are never reused. No test case cited them
(the test register, UI cases and test code reference no SRS-Q-002 to Q-004), so no test IDs changed.

## Engines are not branded browsers

| Playwright project | What it runs | Counts for SRS-Q-013? |
|---|---|---|
| `chromium` | Playwright's bundled open-source Chromium build | No: regression evidence only |
| `firefox` | Playwright's patched Firefox build | No: regression evidence only |
| `webkit` | Playwright's WebKit build (not Safari) | No: regression evidence only |
| `branded-chrome` | Installed **Google Chrome** (`channel: 'chrome'`) | Yes: Chrome |
| `branded-edge` | Installed **Microsoft Edge** (`channel: 'msedge'`) | Yes: Edge |
| (none) | Installed **Mozilla Firefox**, checked manually | Yes: Firefox |

Playwright cannot drive branded Mozilla Firefox, so Firefox is verified by hand with the checklist below.

## Checklist

All items run at a 1280×720 window or larger on Windows 11. In Chrome and Edge the automated UI suite covers every
item (46 cases in `tests/ui`); in Firefox a tester performs each item by hand.

| Item | Check | Automated UI cases |
|---|---|---|
| BC-1 | Home page shows quiz cards; Home, Browse and Create links work | TC-S2-UI-001 |
| BC-2 | Browse search and category filter narrow the quiz list | TC-S2-UI-002, TC-S2-UI-003 |
| BC-3 | Publish a quiz with one multiple choice, one true/false and one fill-in-the-blank question in a new category; the quiz page opens | TC-S2-UI-007 |
| BC-4 | Saving a blank quiz shows the required-field messages and saves nothing | TC-S2-UI-008 |
| BC-5 | Play a quiz to the results screen with feedback, score, answer review and Play Again | TC-S2-UI-015, TC-S2-ST-001 to ST-005 |
| BC-6 | Register, see the username in the navigation, stay signed in after reload, log out and sign in again | TC-ACC-UI-001, TC-ACC-UI-005 |
| BC-7 | All page content and controls are visible and usable, with no horizontal scrolling or overlap | All cases (1280×720 desktop viewport) |

## How to run

### Microsoft Edge and Google Chrome (automated)

From the repository root, after the one-time setup in `docs/sprint2/ui-testing.md` (Node.js, `npm ci`, the
`.venv-ui` Python environment). No `npx playwright install` is needed: these projects use the installed browsers.

```powershell
$env:UI_TEST_PYTHON = (Resolve-Path .venv-ui/Scripts/python.exe).Path
$env:BRANDED_BROWSERS = "msedge,chrome"          # list only the browsers installed on this machine
npm run test:ui -- --project=branded-edge         # or --project=branded-chrome
.venv-ui/Scripts/python.exe tools/ui_tests/record_results.py docs/sprint3/evidence/branded-edge-<YYYY-MM-DD>.json
```

The branded projects are opt-in, so CI and a plain `npm run test:ui` still run only the three engines. Every result
records the exact browser build (`browserVersion`, e.g. `msedge 156.0.4314.58`). Pass a new dated output path to
`record_results.py` so earlier results are kept.

### Mozilla Firefox (manual)

1. Start the app (`docker compose up -d`) and open <http://localhost:8000> in Firefox with a window of at least 1280×720.
2. Record the version from **Help → About Firefox** and the date and time (UTC).
3. Perform BC-1 to BC-7 in order and record Pass or Fail for each, with a note or screenshot for any failure.
4. Add a row to the results table below and to section 7.12 of the cumulative document.

## Results

Dated results are kept; add new rows rather than replacing old ones.

| Browser | Method | Version | Platform | Date (UTC) | Result | Evidence |
|---|---|---|---|---|---|---|
| Microsoft Edge | Automated, `branded-edge` | 156.0.4314.58 | Windows 11 (build 26200) | 2026-11-13 21:08 | **Pass**: 46 of 46 cases, 0 skipped, 0 flaky, 76.4 s | [`evidence/branded-edge-2026-11-13.json`](evidence/branded-edge-2026-11-13.json) |
| Google Chrome | Automated, `branded-chrome` | — | — | — | **Not run**: Chrome is not installed on the machine used for the Edge run | — |
| Mozilla Firefox | Manual checklist BC-1 to BC-7 | — | — | — | **Not run**: Firefox is not installed on the machine used for the Edge run | — |

**Status: partly verified.** SRS-Q-013 is not met until Chrome and Firefox also pass. The Edge run used commit
`6644a48` plus the uncommitted Sprint 3 test changes (the branded projects and version recording); Python reports the
platform as `Windows-10-10.0.26200`, and build 26200 is Windows 11.
