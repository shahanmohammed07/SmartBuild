# SmartBuild Pink Website

This is a private, single-file website for your own computer. It does not need Python, an installer, a terminal, a server or GitHub. The official benchmark works offline; an internet connection is needed for the live rebar listings.

## Open it

Double-click `SmartBuild Pink Website.html` and open it with Edge or Chrome. Create a project in the browser. The browser address will begin with `file:///`; there is no public web link.

The top navigation has three pages: **About** explains the estimator, **New project** collects the building details, and **Your projects** contains saved projects, estimates, sketches and backup controls.

Projects and material choices are saved in that browser on this computer. Sketches are stored locally by the browser. Use **Export my backup** before moving to another browser or computer; then open the HTML file there and choose **Import backup**.

## Sketch and CAD imports

- **ASCII DXF:** reads common line and lightweight-polyline geometry, drawing units, CAD dimension entities, text size labels, and entities on layers whose names identify walls, doors or windows. It uses those names to create reviewable opening suggestions. Check and edit every detected door/window size before adding it to quantities.
- **SVG:** reads basic vector lines/polylines/polygons/rectangles, labels and groups. Results depend on the names and structure used by the exporting application.
- **JPG, PNG and WebP:** scans long dark line runs for a rough interior wall allowance. Raster scans do not read dimension text or reliably identify door/window symbols, so enter those manually.
- **PDF, DWG, IFC and RVT:** stored locally as references. Export to ASCII DXF for measured geometry. In AutoCAD, use Save As and select DXF; in Revit export a 2D view/sheet to DXF; for Civil 3D use its DXF export workflow. Some Civil 3D custom objects may be converted to basic CAD primitives during export.

For drawings without units, enter a known building width represented across the drawing. Clear layer names such as `WALL-INT`, `DOOR` and `WINDOW`, plus explicit dimension entities, improve recognition. Files are parsed in the browser and are not uploaded anywhere.

The scanner creates **suggestions**, not verified quantities. Review all detected dimensions, wall lengths and openings; linework, symbols, layer conventions and scales vary between drawings.

The home page includes an Iraqi construction-material benchmark from the latest official bulletin I found (October 2026). It is a monthly national reference, not a live Baghdad quote. The expandable live rebar panel reloads the supplier listings when opened and once a day while the site is open. Listings include multiple Iraqi cities and may not be current or delivered to Baghdad. Use the quote form to enter a checked supplier price, select a project and price class, and apply it to Reinforcing steel. SmartBuild converts tonnes to kilograms, saves the supplier/city/date with the project rate, and includes the source in the CSV export. Check currencies and delivery terms before applying the quote. Other materials remain on the official monthly benchmark. Starter estimate rates are examples; replace them with local supplier quotations and confirm currency, unit, quality, delivery and tax. This is an early concept estimator, not a structural design tool or construction-ready quantity survey.


## Governorate prices and project city

The home page includes the official 2025 Iraqi-origin construction material averages by governorate and a comparison for all 19 governorate centers. The table was published in February 2026, displays IQD, and uses October 2026 official Iraq-wide monthly figures as explicitly labeled fallbacks when a governorate value is absent. The official 2025 city table includes 15 governorates; Erbil, Duhok, Sulaymaniyah and Halabja have no separate local values in that table.

Choose a city when creating a project, or change it in the estimate view. Available local rates for reinforcing steel, large concrete block, ordinary floor tile, wood doors and aluminium windows are loaded into the matching estimate lines. The published table reports one Iraqi-origin average per material, so the same value starts in Normal, Medium and Expensive until edited. Other estimate lines remain starter allowances where the official city table does not provide a comparable unit. City rates are in IQD; choose IQD for automatic application.


## Monthly official price refresh

On the home page, open **Update project prices from a new monthly bulletin**. Follow the official COSIT PDF link, then enter the Iraqi-origin rates and bulletin month for block, rebar, tile, doors and windows. SmartBuild saves these monthly values in this browser, uses them as the newest national rates across city price boards, and updates only project estimate rates that still cite the official benchmark. Manually edited rates and supplier quotes stay intact. The official COSIT publication is a PDF and does not expose a live data feed, so the website cannot automatically fetch or parse future bulletins; this update step is manual. The linked PDF is the October 2026 bulletin until COSIT publishes a newer report and the link is changed accordingly.