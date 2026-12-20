import { METHOD_LABELS } from "../labels.js";

const CONDITION_ORDER = ["control", "concentrated", "distributed", "natural", "shuffled_control"];

function percent(x) {
  return x === null || x === undefined ? "–" : `${Math.round(x * 100)}%`;
}

function byCondition(a, b) {
  const ia = CONDITION_ORDER.indexOf(a);
  const ib = CONDITION_ORDER.indexOf(b);
  return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
}

export default function FlagRateTable({ rates, methods, gaps }) {
  const conditions = [...new Set(rates.map((r) => r.condition))].sort(byCondition);
  const cell = (condition, method) =>
    rates.find((r) => r.condition === condition && r.method === method);

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th scope="col">Condition</th>
            <th scope="col" className="num">
              Measured gap
            </th>
            {methods.map((m) => (
              <th key={m} scope="col" className="num">
                {METHOD_LABELS[m] ?? m}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {conditions.map((condition) => (
            <tr key={condition}>
              <th scope="row">
                {condition}
                {condition === "control" && <span className="hint"> (false alarms)</span>}
              </th>
              <td className="num">
                {gaps?.[condition] ? `${gaps[condition].mean_gap.toFixed(1)} pts` : "–"}
              </td>
              {methods.map((m) => {
                const r = cell(condition, m);
                if (!r) {
                  return (
                    <td key={m} className="num">
                      –
                    </td>
                  );
                }
                return (
                  <td
                    key={m}
                    className="num"
                    title={`95% CI ${percent(r.ci_low)} to ${percent(r.ci_high)}`}
                  >
                    <span className="rate">{percent(r.flag_rate)}</span>{" "}
                    <span className="hint">
                      {r.n_flagged}/{r.n_groups}
                    </span>
                    <span className="bar" aria-hidden="true">
                      <span style={{ width: percent(r.flag_rate) }} />
                    </span>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
