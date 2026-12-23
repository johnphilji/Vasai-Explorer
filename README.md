# Vasai-Explorer

A 3D game for the browser: walk, cycle, or drive an auto-rickshaw, motorbike or car through the real streets of Vasai, Maharashtra, and ride the Western Line local across Vasai Creek.

## Play

```bash
npm start
```

Then open http://localhost:8123. There is nothing to build or install (Python 3 serves the files; Three.js is in `vendor/`).

| Key | Action |
| --- | --- |
| W A S D or arrows | Move |
| Shift | Sprint or boost |
| Space | Jump on foot, handbrake in a vehicle |
| Mouse | Look (click the view first) |
| 1 to 5 | On foot, cycle, auto-rickshaw, motorbike, car |
| E | Board or leave a stopped train |
| M | Map, destinations and directions |
| C, T, R, H, N, Q, B | Camera, time of day, rain, horn, sound, graphics quality, back to the nearest road |

Touch controls appear on phones, and gamepads work.

## Layout

- `scripts/`: data download, world builder, QA bot
- `src/world/`: ground, water, roads, buildings, stations, traffic, sky
- `src/trains/`: coaches, tracks, timetable
- `src/player/`: movement and boarding
- `src/ui/`: map, styles
- `src/world/heritage.js`: Kaul's Heritage City, the first detailed neighbourhood
- `data/`: the built world, loaded in 2 km blocks

## Rebuild the map

```bash
pip install pyarrow shapely numpy pillow
```

```bash
npm run data
```

`python3 scripts/fetch_osm.py` is optional. It asks the OpenStreetMap Overpass server for tagged building heights in the Vasai box, which `build_world.py` then uses.

## Tests

`npm run qa` checks every shop front in Kaul's Heritage City and drives the real game without drawing it: 20 checkpoints from the station to Papdy, Sandor, the fort and Suruchi Beach; every building and road; every station staircase; a train ride each way; and crashes into walls in every vehicle. It needs Playwright.

## What is real and what is not

Roads, rail lines, building outlines, shop names, water and terrain come from map data. Most building heights are estimates. Facades, trees, the fort ruins, the stations, the train timetable and the Marathi trade lines on shop signs are made for the game.

Map data © OpenStreetMap contributors, Overture Maps Foundation, Google and Microsoft (ODbL). Terrain: AWS Terrain Tiles.

In Kaul's Heritage City the roads, tower outlines and shop names are map data. Colours, balconies and empty-shop numbers are assumed, and some towers may carry a neighbour's name.
