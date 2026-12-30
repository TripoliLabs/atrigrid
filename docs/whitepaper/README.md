# Atrigrid white paper

- [`atrigrid-white-paper.pdf`](atrigrid-white-paper.pdf): the white paper, A4.
- [`../../hardware/shopping-list.pdf`](../../hardware/shopping-list.pdf): what to buy for the first three boxes.

Both follow the dashboard's brand: Readex Pro, deep-sea ink `#0c2231`, teal
`#0a6788`, sea-haze `#eef4f8` (see `apps/dashboard/src/style.css`).

## Rebuilding

`src/` holds the layout. The pages are HTML printed to PDF with headless Chrome. The pictures are in `src/img/`, so
nothing has to be rendered first, and the font comes from the dashboard's packages (`pnpm install`).

Build and print twice, so the contents page picks up the page numbers:

```bash
cd docs/whitepaper/src
python build.py && chrome --headless --no-pdf-header-footer --print-to-pdf=out.pdf whitepaper.html
python pages.py out.pdf   # writes pages.json
python build.py && chrome --headless --no-pdf-header-footer --print-to-pdf=../atrigrid-white-paper.pdf whitepaper.html
```

`figures.py` makes `src/img/` again after a new render (see `hardware/render/README.md`). `shop.py` built the shopping list for
the first design; it needs that design's part pictures, which are not kept here.

The map uses OpenStreetMap tiles (© OpenStreetMap contributors, ODbL).
