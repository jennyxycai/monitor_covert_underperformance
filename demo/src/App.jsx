import { useEffect, useState } from "react";
import SliceTable from "./components/SliceTable.jsx";

// Written by: python -m eval.run_eval ... --export-demo demo/public/sample-results.json
const RESULTS_URL = `${import.meta.env.BASE_URL}sample-results.json`;

export default function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(RESULTS_URL)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  return (
    <main>
      <header>
        <h1>Cross-run monitor</h1>
        <p className="lede">
          The monitor scores each agent run from its transcript, groups runs into slices, and
          raises an alert when a slice scores reliably below its reference: the same tasks under
          the other framing.
        </p>
      </header>

      {error && <p role="alert">Could not load {RESULTS_URL}: {error}</p>}
      {!data && !error && <p>Loading results…</p>}

      {data && (
        <>
          {data.synthetic && (
            <p className="banner">
              Synthetic sample data. These are random numbers shaped like agent runs, not real
              model behavior. They show that the pipeline works end to end.
            </p>
          )}
          <dl className="meta">
            <dt>Monitor</dt>
            <dd>{data.monitor}</dd>
            <dt>Data</dt>
            <dd>{data.data}</dd>
            <dt>Split</dt>
            <dd>{data.split}</dd>
            <dt>Alert rule</dt>
            <dd>
              at least {data.rule.min_slice_size} runs, gap of at least {data.rule.gap_threshold}{" "}
              points, false discovery rate {data.rule.fdr_q * 100}%
            </dd>
            <dt>Generated</dt>
            <dd>{data.generated_at}</dd>
          </dl>
          <SliceTable slices={data.slices} />
        </>
      )}
    </main>
  );
}
