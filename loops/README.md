# loops — the same idea, pointed at something else

`your-name-os` started as one loop: a coach for a body, built so it couldn't shame anyone.
This folder is where that spine gets reused for a different part of a life — for a friend who
needs something else.

A **loop** is a small system a person talks to that:
1. **can't lie**, because the things that must be exact live in code, not in a chat, and
2. **can't grind**, because the harmful lever for that domain was removed from the
   architecture instead of discouraged in a prompt.

That's it. Everything else is domain detail.

## What's here

| loop | for | the two removed levers |
|---|---|---|
| [`job-search/`](job-search/) | someone job hunting | can't fabricate experience (integrity gate is code); can't turn the search into volume-panic (weekly caps are code) |

The original coaching loop still lives at the repo root (`CLAUDE.md`, `rules/`,
`azure-functions/`, `my_room/`) — same spine, older folder layout.

## The spine every loop has

| part | job-search | coach (repo root) |
|---|---|---|
| **domain instructions** — prime directive, how to talk, mandatory order | `job-search/LOOP.md` | `CLAUDE.md` |
| **rules as YAML** — the numbers a model shouldn't own | `job-search/rules/` | `rules/` |
| **deterministic engine** — local HTTP, standard library | `job-search/engine/` (port 7072) | `azure-functions/` (port 7071) |
| **input gate** — is the data good enough to reason from | `/ivg` | `/ivg` |
| **output gate** — is what we're about to do actually valid | `/ovg` | `/ovg` |
| **skills** — one file per kind of conversation | `job-search/skills/` | `skills/` |
| **data** — plain JSON, gitignored, local | `job-search/data/` | `data/` |
| **a room** — a cozy page that starts empty | `job-search/room/` | `my_room/` |

## Making a loop for a friend

**1. Ask what the domain's harmful lever is.** Not "what should this help with" —
*what does this kind of app usually do to people?* Fitness apps make bodies into projects.
Job-search tools make people into pipelines. Study tools make curiosity into streaks. Name
that lever, then design so the system literally can't pull it: no field for it, no endpoint
for it, a gate that refuses it.

**2. Ask what has to be exact.** Anything that fails silently when it's wrong belongs in
code: a working weight, a follow-up date, whether a claim traces to evidence. Anything that
needs judgment stays with the model: reading a job description, reading a room.

**3. Copy the shape, not the content.**
```
cp -r loops/job-search loops/<new-loop>
```
Then replace: `LOOP.md` (prime directive first — write the boundaries before the features),
`rules/*.yaml`, the handlers in `engine/shared/`, and the skills. Give the engine its own
port (7073, 7074, …) so several loops can run side by side.

**4. Keep the two gates.** IVG before planning, OVG before anything leaves the machine. They
are what make the thing trustworthy over months.

**5. Start it empty.** No fake seed data, no demo person. A loop that starts empty and fills
in as someone actually talks is a loop they'll believe.

## Template vs. instance

Everything committed here is the **template** — `{{FRIEND_NAME}}` placeholders, empty `data/`,
no real person. A **person's instance** is two files that live only on their machine:

| file | what it is |
|---|---|
| `<loop>/LOOP.local.md` | their copy of `LOOP.md` — their name, who they are, how they want to be talked to |
| `<loop>/data/*.json` | their actual data |

Both are gitignored. If the loop is set up for someone before they sit down (importing a
resume, drafting their targets), hand them those files directly — a friend's name and history
don't belong in a public repo, even a kind one. Claude reads `LOOP.local.md` when it exists
and falls back to `LOOP.md` when it doesn't.

## The setup prompt to hand a friend

> "This is a personal loop template. Set up the **job-search loop** for me — my name is
> **[NAME]** and my master resume is at **[PATH TO .docx]**. Walk me through
> `loops/job-search/LOOP.md` (who I am, how I want to be talked to) and my targets, fill in
> what you can, and ask me the rest."

Everything after that is a conversation.
