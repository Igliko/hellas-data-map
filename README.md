# Hellas Civ 🏛️

![Hellas Civ](preview.png)

**Live map:** https://igliko.github.io/hellas-data-map/

Greece as a Civilization-style hex map, built from real public data. Inspired by Andrej Karpathy's US version.

Open `index.html` in a browser. It is one self-contained file and also works on phones (pinch to zoom, tap tiles and cities).

## What's in it

- **1,849 land hexes**, each about 10 km across (≈79 km²), painted from real elevation and satellite land cover: forests, fields, towns, hills, snowy peaks.
- **162 cities** with 2021, 2011, 2001 and 1991 census populations, plus **521 towns and villages** (over 1,500 people) shown as you zoom in.
- **222 named islands** with area and population, and a search box for every city, town, island, municipality and site.
- **325 municipalities** with 2021 census population, area, density and official terrain type.
- **52 regional units (NUTS3)** with GDP, population and jobs by sector.
- **Roads, railways and ferry lines**, 3,400 earthquakes (M4+ since 1998), climate (temperature and rain for every tile), Blue Flag beaches, Natura 2000 areas, hospitals, power plants and protected local products (PDO/PGI).
- **History and faith:** archaeological sites, castles, museums, monasteries, cathedrals, and the ancient name of 84 modern towns (Patras = Patrai, Volos = Iolcos…).
- **People:** median age, share over 65, unemployment, university degrees, household income and tourist nights.
- **Civ language:** gold = GDP, food = farmland + farm jobs + local products, production = industry + forests + mines + power plants, science = universities, culture = UNESCO wonders + sites, castles and museums, faith = monasteries and cathedrals. A city's districts are its regional unit's real job specialisations (location quotient ≥ 1.15).
- **46 lenses** in 7 groups, 15 advisors, an Explorer (table + scatter plot for regions, municipalities and cities), a City View and an automatic Tour.

## Screenshots

|  |  |
|---|---|
| ![All of Greece](screenshots/hellas-civ-1-greece.png)<br>All of Greece | ![Roads, rail & ferries](screenshots/hellas-civ-9-roads-rail-ferries.png)<br>Roads, rail & ferries |
| ![Thessaly & Macedonia](screenshots/hellas-civ-2-thessaly-macedonia.png)<br>Thessaly & Macedonia | ![Peloponnese](screenshots/hellas-civ-3-peloponnese.png)<br>Peloponnese |
| ![Earthquakes since 1998](screenshots/hellas-civ-10-earthquakes.png)<br>Earthquakes since 1998 | ![Summer heat](screenshots/hellas-civ-11-summer-heat.png)<br>Summer heat |
| ![History](screenshots/hellas-civ-12-history-peloponnese.png)<br>History | ![Blue Flag beaches](screenshots/hellas-civ-14-blue-flag-beaches.png)<br>Blue Flag beaches |
| ![Local products](screenshots/hellas-civ-15-local-products.png)<br>Local products | ![Land cover](screenshots/hellas-civ-4-land-cover.png)<br>Land cover |
| ![City growth](screenshots/hellas-civ-5-city-growth.png)<br>City growth | ![Cyclades](screenshots/hellas-civ-8-cyclades.png)<br>Cyclades |
| ![City view: Patras](screenshots/hellas-civ-13-city-view-patras.png)<br>City view: Patras | ![City view: Larissa](screenshots/hellas-civ-6-city-view-larissa.png)<br>City view: Larissa |
| ![Region view: Achaia](screenshots/hellas-civ-16-region-view-achaia.png)<br>Region view: Achaia | ![Explorer](screenshots/hellas-civ-7-explorer.png)<br>Explorer |
| ![46 lenses](screenshots/hellas-civ-17-lenses.png)<br>46 lenses |  |

## Data sources

| Data | Source |
|---|---|
| Population, GDP (2022) | Eurostat `nama_10r_3popgdp`, `nama_10r_3gdp` |
| Jobs by sector (2021) | Eurostat `nama_10r_3empers` |
| Elevation | Copernicus GLO-90 DEM via the Open-Meteo elevation API |
| Land cover | Esri / Impact Observatory Sentinel-2 10 m land cover |
| Municipalities | ELSTAT 2021 census via [greek-ota](https://github.com/AchillesKal/greek-ota); boundaries from [geoBoundaries](https://www.geoboundaries.org/) |
| City populations | ELSTAT censuses via Wikipedia's *List of cities in Greece* |
| City coordinates | GeoNames (via cities.json) |
| Islands, towns and villages | Wikidata (island areas of the 50 largest checked against Wikipedia's *List of islands of Greece*) |
| Coastline, rivers, lakes | Natural Earth 1:10m |
| Regional boundaries | Eurostat GISCO NUTS 2021 (via eurostat/Nuts2json) |
| Median age, 65+ (2023), unemployment, degrees, income, tourist nights | Eurostat regional tables (NUTS3 / NUTS2) |
| Climate (2023–24 averages) | ERA5 via the Open-Meteo archive API, corrected for height |
| Earthquakes M4+ (1998–2026) | EMSC catalogue (seismicportal.eu) |
| Roads, railways, ferries | Natural Earth 1:10m |
| Sites, castles, museums, monasteries, cathedrals, hospitals, ancient cities, Natura 2000 | Wikidata (better-known places only) |
| Power plants | WRI Global Power Plant Database (2021) |
| Blue Flag beaches (2024) | Blue Flag / EEPF list of 625 beaches, via travel.gr |
| PDO / PGI products | Ministry of Rural Development and Food list (2014), placed by hand |
| Wonders, peaks, parks, universities, power plants, ports, airports, products, disasters | Public lists placed by hand (see `build/poi.py`), accurate to about one tile |

## Notes

- Population per tile comes from each municipality's census total, split by area. GDP per tile is each regional unit's GDP split by population.
- Land cover is sampled about 3 times per tile, so small tiles are approximate.
- Climate comes from 116 ERA5 points, spread to tiles and corrected for height (−0.65 °C per 100 m), so it is smooth, not station-exact.
- Earthquakes start in 1998 (EMSC). The power plant list has big plants only; many small wind and solar parks are missing.
- Boundaries are the 2011 Kallikratis ones: the 2019 splits of Corfu, Kefalonia, Lesvos and Samos are shown merged.

## Licence

Code: MIT (see `LICENSE`). Data keeps its own licences: Eurostat, geoBoundaries, GeoNames, WRI and the Esri / Impact Observatory / Microsoft land cover are CC BY 4.0; Wikidata is CC0; ERA5 / Open-Meteo is CC BY 4.0; Natural Earth is public domain; Wikipedia text is CC BY-SA (only census numbers are used).

## Rebuilding

`build/grid.py` builds the hex grid, `build/build_data.py` (with `muni.py`, `places.py` and `extras.py`) combines everything into `data/data.json`, and the page is `build/template.html` with that JSON inserted at `__DATA__`. The earthquake list is stored gzipped (`raw_quakes.txt.gz`) and the power plant file is cut to Greece (`gppd_greece.csv`); unzip/rename them before rebuilding. The raw downloads (Natural Earth, NUTS, geoBoundaries, greek-ota) are not committed; the scripts expect them in a `data/` folder.
