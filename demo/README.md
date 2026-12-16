# demo

The end product: a web app that shows the monitor working. For now it is a basic Vite + React app with one page: the slices the monitor tested, their gaps with 95% confidence intervals, adjusted p-values, and which ones raised an alert, next to the ground truth.

It reads `public/sample-results.json`, which comes from **synthetic** runs (random numbers shaped like agent runs, not real model behavior). The page says so in a banner.

## Run it

Node 20.19+ or 22.12+:

```bash
npm install
npm run dev        # development server
npm run build      # production build into dist/ (git-ignored)
npm run preview    # serve the build
```

## Refresh the data

From the repo root:

```bash
python -m eval.run_eval --data synthetic --monitor v1a --export-demo demo/public/sample-results.json
```

Point `--data` at real runs once they are downloaded. The JSON holds the run's settings, metrics, and one entry per slice (the same fields as `slices.json` in `eval/results/`).

## Layout

| Path | What it holds |
|---|---|
| `src/App.jsx` | Loads the results file; shows the summary and the table |
| `src/components/SliceTable.jsx` | The slice table, alerts first |
| `src/index.css` | Styles, with light and dark mode |
| `public/sample-results.json` | Sample data from synthetic runs |

## Ideas for next steps

- Show real results, with a switch between monitor versions and information-access conditions.
- A page per alert: example runs, the signals that drove the gap, and links to transcripts.
- Detection curves: runs to detection against gap size, cross-run vs per-run monitor (RQ1).
- A streaming view that replays runs in arrival order and shows when each slice alerts (stage 6).
