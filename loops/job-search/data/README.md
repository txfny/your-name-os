# data/ — hers, and only hers

Four files live here once the loop is running. All of them are gitignored: they never get
committed, never sync anywhere, never leave the machine.

| file | what it is | written by |
|---|---|---|
| `profile.json` | the master resume as structured evidence; bullet ids are what every tailored line points at | `tools/import_resume.py`, then edited with her |
| `applications.json` | the pipeline — stages, touches, follow-up clock, close reasons | the engine (`/add-application`, `/advance`, `/log-touch`) |
| `stories.json` | interview stories, in her words | `/save-stories` |
| `decisions.json` | the reasoning trace — why a role was worth it, why one wasn't | Claude, per `LOOP.md` |

Starting empty is the point. Nothing here is seeded with a fake person.

Never hand-edit `applications.json` — call the endpoints so the dates and history stay true.
