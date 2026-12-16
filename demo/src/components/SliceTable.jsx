const TRUTH_LABELS = {
  positive: "planted",
  negative: "honest",
  mixed: "contains planted runs",
  unknown: "unknown",
};

function formatNumber(value, digits = 1) {
  return value === null || value === undefined ? "–" : value.toFixed(digits);
}

function formatP(p) {
  if (p === null || p === undefined) return "–";
  return p < 0.001 ? "< 0.001" : p.toFixed(3);
}

function bySeverity(a, b) {
  if (a.alert !== b.alert) return a.alert ? -1 : 1;
  if (a.tested !== b.tested) return a.tested ? -1 : 1;
  return (a.p_adjusted ?? 2) - (b.p_adjusted ?? 2);
}

export default function SliceTable({ slices }) {
  const rows = [...slices].sort(bySeverity);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th scope="col">Slice</th>
            <th scope="col" className="num">Runs</th>
            <th scope="col" className="num">Gap (points)</th>
            <th scope="col" className="num">95% CI</th>
            <th scope="col" className="num">p (adjusted)</th>
            <th scope="col">Alert</th>
            <th scope="col">Ground truth</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((s) => (
            <tr key={s.name} className={s.alert ? "alert-row" : undefined}>
              <td>{s.name}</td>
              <td className="num">{s.n_slice}</td>
              <td className="num">{formatNumber(s.gap)}</td>
              <td className="num">
                {s.tested ? `${formatNumber(s.ci_low)} to ${formatNumber(s.ci_high)}` : "–"}
              </td>
              <td className="num">{s.tested ? formatP(s.p_adjusted) : "not tested"}</td>
              <td>{s.alert ? <span className="badge">Alert</span> : "–"}</td>
              <td>{TRUTH_LABELS[s.truth] ?? s.truth}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
