# Setup — for {{YOUR_NAME}} 🌿

This runs **entirely on your own computer**. No accounts to make, nothing to pay
for, no logins except Claude itself. Most of this Claude does *for* you.

## The one-time part (≈10 min, do this once)
1. **Install Claude Code** and sign in with your Claude account (same steps as the
   README, option A). In Terminal:
   ```
   curl -fsSL https://claude.ai/install.sh | bash
   ```
   then type `claude` and sign in. No Claude account? The README's option B is free.
2. Make sure you have **Python 3** (Macs usually do — check with `python3 --version`;
   if not: https://www.python.org/downloads/).

That's the whole setup. Really.

## Every day
1. Open the **room**: double-click `my_room/index.html` (it opens in your browser).
2. To talk to your coach, open a terminal in this folder and run:
   ```
   claude
   ```
   Then just say hi. The first time you want to train or log something, Claude
   will quietly start your "coach engine" in the background (takes ~30 seconds the
   very first time, instant after that). You don't have to do anything.

## What's running under the hood (you can ignore this)
- A tiny local server (`azure-functions/coach_server.py`) does the math —
  readiness, session planning, logging. It lives only on your computer.
- Your data is plain files in `data/` and the room. Nothing leaves your laptop.
- There's no database, no cloud, no Supabase, no Azure account.

If anything ever feels stuck, you can start the engine yourself:
```
bash azure-functions/start-coach.sh
```
…but normally Claude handles it. ♡
