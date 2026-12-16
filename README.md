# Daily revenue extraction

`report.json` holds the assignment ID shown on the chart and the exact whole-dollar revenue (USD) for all 12 date codes, D01 to D12.

The chart shows each exact value as a small image of digits. `extract.txt` is a Python script (standard library only) that decodes those images from a saved copy of the page:

    python -I extract.txt page.html

The decoded values were compared with the digits read from the images by eye, and several with the chart's tooltip. Each is also consistent with the height of its plotted point.
