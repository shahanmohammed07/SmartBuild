# SmartBuild

A local-first construction estimator that creates concept bills of quantities from project details, material price classes, and rough sketch scans.

## Download for Windows

[Download SmartBuild_App_Windows.zip](https://github.com/shahanmohammed07/SmartBuild/raw/refs/heads/main/SmartBuild_App_Windows.zip)

Extract the ZIP and double-click **Start SmartBuild.bat**. Python 3.11 or newer is required. The app runs locally in your browser and creates its database and sketch uploads in a `data` folder beside the app. Keep the server window open while using SmartBuild.

## Included features

- Multiple construction projects and a schematic floor plan canvas.
- Normal, Medium, and Expensive material rates, selectable per estimate line.
- JPG, PNG, and WebP sketch scan for a rough interior-wall takeoff; PDFs can be stored as references.
- CSV and print-ready report exports.

## Sketch estimate limits

The sketch scan is a pixel-line heuristic, not CAD, OCR, or architectural plan recognition. Enter project dimensions accurately and review detected quantities before relying on them. It works best with clear, mostly horizontal and vertical walls.

Estimates are for early planning. Verify all dimensions, engineering, supplier prices, local requirements, and quantities with qualified professionals before construction or purchasing.

## Privacy

This app stores projects and sketch uploads locally. The repository download contains only the app files and a fresh-start package; it does not include any saved project data or sketches.

## Pink standalone website

A browser-only, three-page SmartBuild version with prices for 19 cities that update by themselves. It runs locally in Edge or Chrome without publishing it as a website.

- [Open the website source](SmartBuild_Website/SmartBuild%20Pink%20Website.html)
- [Website setup and price-update instructions](SmartBuild_Website/README.md)
- [How the automatic prices work](updater/README.md)

[![Update prices](https://github.com/shahanmohammed07/SmartBuild/actions/workflows/update-prices.yml/badge.svg)](https://github.com/shahanmohammed07/SmartBuild/actions/workflows/update-prices.yml)

The Windows app above does not use the automatic prices yet; its rates are edited by hand.
