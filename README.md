# Designs by Vishu — Instagram manager

## Try it on your computer (nothing gets posted)
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
# also install ffmpeg (Mac: brew install ffmpeg)
python dashboard.py                                   # open http://127.0.0.1:8787
python -m pytest -q                                   # run the tests
```

## Go live
1. Create a **public** GitHub repository and push this folder to its `main` branch. It must be public because Instagram downloads the images from it. Note that upcoming posts, logs and fetched comments will be visible there.
2. Copy your API key from https://onboard.windsor.ai and add it in the repo: Settings → Secrets and variables → Actions → **Secrets** → `WINDSOR_API_KEY`. Never paste it into a file or a chat.
3. Actions tab → *Designs by Vishu* → Run workflow → `daily`. It only reads. A green run proves the API key connection works.
4. Run workflow → `publish`. Live mode is still off, so this is a dry run.
5. When you are happy with the queue: in the dashboard's Settings switch **Automatic publishing** on, commit and push `data/manager.db`, then add the Actions **variable** `DBV_LIVE` = `true`.
6. Watch the first real post go out. Turn on **Automatic replies** later, once you have seen how comments are classified.

To stop everything: set `DBV_LIVE` to `false`.

The scheduled job commits to `data/`. Run `git pull` before using the dashboard, and push after changing anything in it. GitHub's cron can start late by several minutes or more; a slot missed by over 6 hours is skipped.

## Safety rules in the code
- Max one post a day, max 5 auto-replies per run.
- Case studies, personal posts, and anything that looks sponsored, financial, legal/sensitive or contains a statistical claim are **held** until you press Approve. These are keyword checks, so they reduce risk and do not replace reading your queue.
- Auto-replies only fire when the *whole* comment matches the allowlist in `dbv/comments.py`.
- No code path sends DMs, deletes posts or deletes comments.
- If a publish call fails midway, publishing pauses until the post is confirmed on Instagram, so it can't double-post. If it never appeared, set that row's status back to `ready` in the database.

## Reel 26 Dec: storyboard and optional voiceover
| Time | On screen | Voiceover (if you record one) |
|---|---|---|
| 0–4s | 3 checks for your Figma file | "Before you hand off that Figma file, check three things." |
| 4–8s | Name your layers | "One. Name your layers. Your developer can't do anything with Frame 4827." |
| 8–13s | Resize it | "Two. Drag the frame narrower. If it breaks, fix the auto layout." |
| 13–19s | Design the unhappy states | "Three. Design empty, loading and error, or someone will guess." |
| 19–22s | Then hand it off | "Now hand it off." |

Transitions: 0.4s crossfades. Cover: `media/2026-12-26/cover.jpg`.
