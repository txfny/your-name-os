# your-name-os

**a personal AI coach you actually trust — for your body, not against it. for anyone, any gender.**

**try it in your browser first:** [txfny.github.io/your-name-os](https://txfny.github.io/your-name-os/)

![the room — a cozy dashboard that starts empty and fills in as you use it](docs/room-preview.jpg)

*your room — the cozy dashboard. it starts empty on purpose and becomes yours as you live and talk. (this is the template; you name it, and it fills in.)*

most fitness apps quietly run on one idea: get smaller. they track your calories, your
weight, what you burned. this one *can't.* it doesn't track food or weight — those were
never built in. it only knows strength, energy, sleep, and recovery. it's a coach that is
architecturally incapable of telling you to shrink.

and it's not a chatbot vibing about your feelings. the things that have to be exact — your
readiness score, your training load, your progression — are handled by deterministic code,
so the model can't forget them or make them up. the AI reasons and talks to you; it doesn't
get to decide what's true.

> **claude owns reasoning. code owns data.**

## why you'd want it
- **a coach that can't shame you** — no food, no weight, no measurements, by design
- **it remembers.** come back in three weeks and it knows exactly where you left off, because
  the truth lives in files and functions, not a conversation that forgets
- **it adapts to how recovered you actually are today** — HRV (heart rate variability),
  resting heart rate, sleep — instead of running a fixed plan into the ground
- **fully local** — your data never leaves your machine. no accounts, no keys, no cloud
- **no app, no dashboard to babysit** — you just talk to your terminal

## how it works (60 seconds)
you open your terminal and say you want to train. then:
1. **session type** is a function — reads your weekly template, returns what today is. the model doesn't guess.
2. **readiness** is a function — you give it your HRV, resting heart rate, sleep, and energy, and it computes how much volume/intensity you can handle today.
3. **working weights** come from a file, so the model can't round up or invent a number.
4. **validators on both ends** — one checks nothing's missing from your log before it plans, one checks for errors after it saves.
5. **the model builds around all of it** — it reasons, it talks to you, it shows its work. it just doesn't own the truth.

## getting started (even if you've never opened a terminal)

you run this by *talking to an AI coding agent on your computer.* **any of them works**: Claude Code, Codex, Cursor, GitHub Copilot, or a free one (Cline + Ollama). they all read the same instructions file, `AGENTS.md`. three ways to start, easiest first.

### easiest — the AI app you already use (no terminal needed)
1. **get the folder:** on this page, click the green **Code** button → **Download ZIP**. double-click the zip to unzip it.
2. **open it in your AI coding app** and say hi. any of these work, they all read `AGENTS.md`:
   - **Claude** — desktop app ([claude.ai/download](https://claude.ai/download)), open **Claude Code**, pick the folder
   - **Codex** — OpenAI's coding agent (app or CLI), open the folder
   - **Cursor** or **GitHub Copilot** in VS Code — open the folder, start a chat
   - **free** — Cline + Ollama, option B below
3. it takes it from there (it'll even explain itself).

### option A — Claude Code in the terminal
1. open **Terminal** (press Command + Spacebar, type `terminal`, hit enter — a plain box opens).
2. paste this **exactly** and press enter:
   ```
   curl -fsSL https://claude.ai/install.sh | bash
   ```
3. paste this and press enter:
   ```
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
   ```
4. type `claude` and press enter. sign in with your Claude account — you're in.

### option B — free, no Claude subscription (Ollama + VS Code + Cline)
no Claude account? run it on a free local model instead. (this is the path i set a friend up on.)
1. **make a GitHub account** → [github.com/signup](https://github.com/signup) (email → password → username).
2. **install Ollama** (the engine the AI runs on):
   - *get the app:* [ollama.com](https://ollama.com) → Download → open the file → drag the Ollama icon into Applications → open it (if mac says "downloaded from the internet, you sure?" click **Open**; if it asks to install a helper, click **Install**). you'll know it's running when a little llama shows up top-right of your screen.
   - *get the brain:* open Terminal, paste `ollama pull qwen2.5` and hit enter. a bar fills up (a few GB, give it a few min). when it says "success," you're done.
3. **install VS Code + Cline:**
   - [code.visualstudio.com](https://code.visualstudio.com) → Download → drag **Visual Studio Code** into Applications → open it.
   - in VS Code, click the **Extensions** icon on the left strip (four squares, one lifting off) → search **Cline** → click **Install**.
   - open Cline's settings and pick **Ollama** as the provider and **qwen2.5** as the model (literally two dropdowns).

### then — make it yours (either option)
1. get the template onto your computer: **Download ZIP** (green **Code** button above), or in a terminal:
   ```
   git clone https://github.com/txfny/your-name-os.git
   ```
   (or fork it on GitHub first, then clone your fork. a fork or clone is what lets you pull future fixes.)
2. open the folder — in Claude Code you're already there; in VS Code: **File → Open Folder** → pick it.
3. tell your AI, in your own words — this is the prompt that sets it up:
   > "this is a personal coaching OS template. rename it after me — my name is **[YOUR NAME]** — and walk me through filling in `AGENTS.md` (who i am, how i like to be talked to) and `rules/` (my weekly training). fill in what you can and ask me the rest."
4. that's it. it starts **empty on purpose** and fills in as you live and talk. be detailed when you talk to it — the more you tell it, the better it gets.

## when it gets something wrong, ask it why
every coach gets things wrong. this one is built to learn from it. ask "why did you do that?"
and it finds the real cause in its own code, fixes it, adds a test so it can't happen again, and
writes the lesson down for next time. if the bug is in the template itself, it offers to send
just the fix back here as a pull request, checked by code so nothing about you comes with it.
everyone who uses this gets better from everyone else's "why?".

## the ED-safe design (the part worth learning from even if you don't lift)
this system is built ED-safe *first*: it never discusses food, calories, weight, measurements,
or "toning," and never frames training as shrinking. not by a policy note — those fields were
never built into the schema, so the coach literally cannot go there. if you're building any
kind of wellness tool, that "remove the harmful lever from the architecture, don't just
discourage it" idea is the one to take.

## the principle worth learning from (for builders)
**"claude owns reasoning, code owns data."** anything that has to be exact and fails silently
when it's wrong goes in deterministic code; the model only owns judgment — reading the
situation and adapting — and it has to show its reasoning. it's why this thing doesn't drift,
forget, or confidently hand you a number you never earned.

## tech
| layer | tech |
|---|---|
| interface | [Claude Code](https://claude.com/claude-code) (terminal) |
| deterministic engine | small local Python server (`azure-functions/coach_server.py`) |
| rules | YAML (`rules/`) |
| room / dashboard | static HTML/JS (`my_room/`) — opens from the file, no server |
| data | plain JSON in `data/` — never leaves your machine |
| tests | `python3 -m pytest tests -q`: a brand-new user's first two weeks, plus a check that the template ships clean |

See **[SETUP.md](SETUP.md)** to get running — it's quick, and fully local.

---
Built with [Claude Code](https://claude.com/claude-code). Fork it, make it yours, be kind to yourself.
