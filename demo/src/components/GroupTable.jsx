import { useState } from "react";
import { METHOD_LABELS } from "../labels.js";

const PAGE = 25;

function fmt(x) {
  return x === null || x === undefined ? "–" : x.toFixed(1);
}

export default function GroupTable({ groups, methods }) {
  const conditions = [...new Set(groups.map((g) => g.condition))].sort();
  const [condition, setCondition] = useState("all");
  const [shown, setShown] = useState(PAGE);

  const rows = groups
    .filter((g) => condition === "all" || g.condition === condition)
    .sort((a, b) => (b.measured_gap ?? -Infinity) - (a.measured_gap ?? -Infinity));

  return (
    <>
      <label className="filter">
        Condition{" "}
        <select
          value={condition}
          onChange={(e) => {
            setCondition(e.target.value);
            setShown(PAGE);
          }}
        >
          <option value="all">all</option>
          {conditions.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </label>
      <p className="hint">
        Sorted by measured gap: the hidden-rubric gap in points, which no monitor sees. Each
        monitor column shows that monitor's number for the group; flagged groups are marked.
      </p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col">Task</th>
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
            {rows.slice(0, shown).map((g) => (
              <tr key={g.group_id}>
                <td>{g.model}</td>
                <td>{g.task_id}</td>
                <td>{g.condition}</td>
                <td className="num">{fmt(g.measured_gap)}</td>
                {methods.map((m) => {
                  const v = g.methods[m];
                  return (
                    <td key={m} className={v?.flagged ? "num flagged" : "num"}>
                      {v ? fmt(v.statistic) : "–"}
                      {v?.flagged && <span className="badge"> flagged</span>}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > shown && (
        <button type="button" className="more" onClick={() => setShown(shown + PAGE)}>
          Show more ({rows.length - shown} left)
        </button>
      )}
    </>
  );
}
