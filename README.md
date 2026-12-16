# Daily revenue extraction

`report.json` holds the assignment ID shown on the chart and the exact whole-dollar (USD) revenue for each of the 12 date codes, D01 to D12.

The values come from the digit images that the chart shows in its tooltip, not from estimates of point positions. `extract.txt` is a Python script that decodes those images from a saved copy of the page:

    python extract.txt page.html

It checks that the date codes run without gaps and that each value agrees with the plotted height of its point.
