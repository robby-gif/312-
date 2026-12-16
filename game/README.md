# Friday at 312: the game

A fixed-view point-and-click test, separate from the ideas board. Plain HTML, CSS and JavaScript, no build step.

- `index.html` - markup, styles, Pixel lab dialog
- `game.js` - scenes, choices, endings, Pixel lab
- `art/` - kitchen day and night (concept art), `title-house.png` (the real house, pixelated in the lab's 32-color palette)
- `test_game.py` - browser check of every route and all three endings

Play it on the site at `/play/` (same house code as the board).

Run it alone: `python3 -m http.server 8000 --bind 127.0.0.1` in this folder, then open http://127.0.0.1:8000

Test it: with that server running, `python3 test_game.py`

Scenes and dialogue here are samples for the prototype, not claimed memories.
