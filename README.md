# Friday at 312 - idea intake

A small Flask board where the house drops quests, characters, rooms, stories and photos for the game.

- `HOUSE_CODE` - shared code everyone types once to get in.
- `PLAYERS` - comma-separated names shown as "Who are you?" chips.
- `DATABASE_URL` - Postgres on Render. Without it the app uses a local SQLite file.
- `/export.json` - everything on the board, for building the design doc.

Run locally: `pip install flask && HOUSE_CODE=test python app.py`, then open http://localhost:5312
