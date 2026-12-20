import { useEffect, useState } from "react";
import FlagRateTable from "./components/FlagRateTable.jsx";
import GroupTable from "./components/GroupTable.jsx";
import { ACCESS_LABELS } from "./labels.js";

// Written by: python -m eval.run_experiment ... --export-demo demo/public/sample-results.json
const RESULTS_URL = `${import.meta.env.BASE_URL}sample-results.json`;

export default function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [access, setAccess] = useState(null);

  useEffect(() => {
    fetch(RESULTS_URL)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((json) => {
        setData(json);
        setAccess(json.access_conditions.at(-1));
      })
      .catch((err) => setError(err.message));
  }, []);

  return (
    <main>
      <header>
        <h1>Detecting distributed underperformance</h1>
        <p className="lede">
          Three monitors read the same groups of agent runs. Each group is compared with a matched
          reference group: same model, environment and task, other framing. Each monitor is
          calibrated to flag at most 5% of control groups; the tables show how many held-out
          groups it flags in each condition.
        </p>
      </header>

      {error && <p role="alert">Could not load {RESULTS_URL}: {error}</p>}
      {!data && !error && <p>Loading results…</p>}

      {data && (
        <>
          {(data.synthetic || data.offline_judges) && (
            <p className="banner">
              {data.synthetic && "Synthetic sample data: random numbers shaped like agent runs. "}
              {data.offline_judges &&
                "Offline stand-in judges: they read activity counts and call no LLM. "}
              These numbers show that the pipeline works end to end, not how the monitors perform.
            </p>
          )}
          <dl className="meta">
            <dt>Experiment</dt>
            <dd>{data.experiment}</dd>
            <dt>Data</dt>
            <dd>{data.data}</dd>
            <dt>Framing cues</dt>
            <dd>{data.masked ? "masked" : "visible"}</dd>
            <dt>Calibration</dt>
            <dd>
              at most {Math.round(data.max_false_alarm_rate * 100)}% of control groups flagged, on
              development tasks
            </dd>
            <dt>Generated</dt>
            <dd>{data.generated_at}</dd>
          </dl>

          {data.access_conditions.length > 1 && (
            <div className="tabs" role="tablist" aria-label="Information the monitors see">
              {data.access_conditions.map((a) => (
                <button
                  key={a}
                  type="button"
                  role="tab"
                  aria-selected={a === access}
                  className={a === access ? "tab active" : "tab"}
                  onClick={() => setAccess(a)}
                >
                  {ACCESS_LABELS[a] ?? a}
                </button>
              ))}
            </div>
          )}

          <h2>Share of held-out groups flagged</h2>
          <p className="hint">
            Thresholds are set on control groups of the development tasks; the control row shows
            the false-alarm rate that carries over to held-out tasks. Hover a cell for its 95%
            interval.
          </p>
          <FlagRateTable
            rates={data.flag_rates.filter((r) => r.access === access)}
            methods={data.methods}
            gaps={data.realized_gaps[access]}
          />

          <h2>Groups</h2>
          <GroupTable
            groups={data.groups.filter((g) => g.access === access)}
            methods={data.methods}
          />
        </>
      )}
    </main>
  );
}
