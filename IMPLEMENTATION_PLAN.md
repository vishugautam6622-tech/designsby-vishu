# Implementation plan and status — 17 December 2026

## Architecture
```
GitHub Actions (cron)  ->  python -m dbv publish | comments | daily
        |                         |
   data/manager.db (SQLite)   Windsor.ai MCP (API key)  ->  Instagram
        |                         
   dashboard.py (local)       media/ served as public raw GitHub URLs
```
PostFast is left out: it has no active plan, and it requires manual approval per post.

## Phases
| # | Phase | Status | Evidence |
|---|---|---|---|
| 1 | Inspect connectors | Done | CONNECTOR_MAP.md |
| 2 | Connector registry / client | Done | Client tested over HTTP against a local mock MCP server. Not yet run against Windsor with an API key |
| 3 | Database | Done | Automated tests |
| 4 | Content generation | Partial | Templates, calendar, 42 seed ideas, 6 finished posts. **New copy is written by you (dashboard) or by Claude on request; no LLM runs unattended** |
| 5 | Graphics and video | Done | Real 1080x1350 JPEGs and a 1080x1920 H.264 reel. Text-motion only, silent track, no voiceover audio |
| 6 | Publishing | Built (on Windsor, not PostFast) | Validation, duplicates, dry run, retry limits tested. **No real post made** |
| 7 | Comments | Built | Classifier and allowlist tested on sample comments. **No real reply sent** (no comments exist) |
| 8 | Analytics and learning | Built | Fields verified live through Windsor. Learning loop waits for 8 posts with reach data |
| 9 | Dashboard | Done | All 10 sections loaded; generators, approve/hold, checks, settings, reports clicked through |
| 10 | Persistent scheduling | Written, not deployed | `.github/workflows/instagram.yml`; needs your GitHub repo and API key |
| 11 | Integration tests | Local done | 39 automated tests pass. Live end-to-end pending |
| 12 | Activate | **Not done** | Off by default; needs the steps in README.md |

## Not built yet
- Unattended copywriting (needs an LLM API key and a review policy).
- The research agent collects topic leads from three RSS feeds; it has not been run against the live feeds, and it does not write posts from them.
- Automatic posting-time changes. There is no audience data yet; you can change the time in Settings.
- AI voiceover for reels.
