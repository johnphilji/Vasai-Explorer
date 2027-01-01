# FR CRCE campus life

An unofficial 3D campus game of Fr. Conceicao Rodrigues College of Engineering, Bandra. Not made or approved by the college; the people and conversations are made up.

Run it with any static server from this folder, then open http://localhost:8000

    python3 -m http.server 8000

Walk with W A S D, look with the mouse, E to talk or use, M for the map, Tab for things to do.

- `src/college.js` the main building and its nine floors
- `src/campus.js` the campus grounds; `src/yard.js` the technical school, workshop, sunken court and yard
- `src/city.js` Bandra around it, collisions and routes
- `src/play.js` the activities, `src/life.js` timetable, tasks and conversations
- `src/kit.js` scanned models, plants and cars, `src/scan.js` scanned surfaces and skies, `src/folk.js` people
- `scripts/build_scan.py`, `build_models.py` (with `bake.html`) and `build_people.py` (with `rocketbox.html`) pack the downloaded art into `data/`
- the other `scripts/` rebuild `data/campus.json` from map data

Art and its licences: see [CREDITS.md](CREDITS.md).

Map data: OpenStreetMap contributors (ODbL) and Overture Maps. Lab names and room numbers: frcrce.ac.in. Where rooms sit on each floor is assumed.

## Speed

`src/lod.js` decides before each frame what is in sight and how much detail it needs, and light versions throw the shadows. `scripts/build_lod.mjs` makes those light versions of people and trees; run it after `build_people.py` or `build_models.py`. In the menu, Graphics: automatic lowers sharpness first and quality second when a device falls behind.
