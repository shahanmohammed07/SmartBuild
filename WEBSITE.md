# SmartBuild website

Open it at **https://shahanmohammed07.github.io/SmartBuild/**. The site is one file, `index.html`, and needs no installer or account. The last prices it collected work offline; an internet connection is needed to get newer ones.

## Open it

Use the link above, or download the repository and double-click `index.html` to use it offline. Anyone with the link can open the site, but each person sees only the projects saved in their own browser.

Projects made in an older downloaded copy do not appear at the link by themselves. Use **Export my backup** in the old copy, then **Import backup** on the website. Importing replaces the projects already saved there.

The top navigation has three pages: **About** explains the estimator, **New project** collects the building details, and **Your projects** contains saved projects, estimates, sketches and backup controls.

Projects and material choices are saved in that browser on this computer. Sketches are stored locally by the browser. Use **Export my backup** before moving to another browser or computer; then open the HTML file there and choose **Import backup**.

## Sketch and CAD imports

- **ASCII DXF:** reads common line and lightweight-polyline geometry, drawing units, CAD dimension entities, text size labels, and entities on layers whose names identify walls, doors or windows. It uses those names to create reviewable opening suggestions. Check and edit every detected door/window size before adding it to quantities.
- **SVG:** reads basic vector lines/polylines/polygons/rectangles, labels and groups. Results depend on the names and structure used by the exporting application.
- **JPG, PNG and WebP:** scans long dark line runs for a rough interior wall allowance. Raster scans do not read dimension text or reliably identify door/window symbols, so enter those manually.
- **PDF, DWG, IFC and RVT:** stored locally as references. Export to ASCII DXF for measured geometry. In AutoCAD, use Save As and select DXF; in Revit export a 2D view/sheet to DXF; for Civil 3D use its DXF export workflow. Some Civil 3D custom objects may be converted to basic CAD primitives during export.

For drawings without units, enter a known building width represented across the drawing. Clear layer names such as `WALL-INT`, `DOOR` and `WINDOW`, plus explicit dimension entities, improve recognition. Files are parsed in the browser and are not uploaded anywhere.

The scanner creates **suggestions**, not verified quantities. Review all detected dimensions, wall lengths and openings; linework, symbols, layer conventions and scales vary between drawings.

## Prices that update themselves

The site loads `data/prices.json` from this repository when it opens and every six hours while it stays open. That file is refreshed daily by the [price updater](updater/README.md).

| Price | Source | How often it changes |
| --- | --- | --- |
| Rebar in Erbil, Sulaymaniyah, Basra, Nasiriyah, Hillah and Karbala | Median of mill prices on Al Hadeed Online, without transport | Daily check |
| Rebar in Duhok and Halabja | The nearest listed market (Erbil and Sulaymaniyah) | Daily check |
| Other materials in the 15 governorates with official local data | **Estimate:** 2025 city average moved by the official national change | Monthly |
| Other materials in Erbil, Duhok, Sulaymaniyah and Halabja | Official Iraq-wide average, because no local figure is published | Monthly |
| Daily wages | Official wages per governorate; Iraq average for the Kurdistan Region | Monthly |

Every price on the page shows its source and date. In a project, only rates that follow these sources are updated. A rate you edit, or a supplier quote you apply, is never overwritten. USD projects are converted at the collected market rate.

Reinforcing steel, 20 cm block, ceramic tile, doors and windows follow published prices. The other estimate lines are starter examples; replace them with local quotes.

Inside each project you can also compare the materials total across all 19 cities, add a labour cost from official wages, and see how much the last price update moved the estimate.

If the automatic update ever stops, open **Enter bulletin prices by hand (backup)** on the home page.

This is an early concept estimator, not a structural design tool or construction-ready quantity survey.
