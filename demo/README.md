# demo

The end product: a web app that shows the three monitors at work. For now it is a basic Vite + React app with one page:

- **Share of held-out groups flagged**: for each monitor and condition (control, concentrated, distributed), how many held-out groups it flags, with the measured (hidden-rubric) gap of each condition. The control row is the false-alarm rate. Tabs switch between "without" and "with reasoning traces" when the results have both.
- **Groups**: every held-out group, sorted by its measured gap, with each monitor's number and whether it flagged the group. Filter by condition.

It reads `public/sample-results.json`, which comes from **synthetic** runs judged by **offline stand-in judges** (activity counts, no LLM). The page says so in a banner. These numbers show the pipeline works; they say nothing about how the monitors compare.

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
python -m eval.run_experiment --experiment 2 --export-demo demo/public/sample-results.json
```

Point `--data` at real runs, and add `--judge anthropic`, once they exist. The JSON holds the experiment's settings, thresholds, flag rates, realized gaps, and one entry per held-out group with every monitor's statistic and flag.

## Layout

| Path | What it holds |
|---|---|
| `src/App.jsx` | Loads the results file; shows the summary, the access tabs and both tables |
| `src/components/FlagRateTable.jsx` | Flag rate per monitor and condition, with counts and a bar; hover for the 95% interval |
| `src/components/GroupTable.jsx` | One row per group, sorted by measured gap, with a condition filter |
| `src/labels.js` | Display names of the monitors and access conditions |
| `src/index.css` | Styles, with light and dark mode |
| `public/sample-results.json` | Sample data from synthetic runs and offline judges |

## Ideas for next steps

- Detection curves: flag rate against measured loss, per monitor (experiment 3).
- A page per group: the collective judge's recurring patterns next to each run's judge output and transcript.
- A switch between masked and unmasked framing cues.
