import type { AnalysisSnapshot, GoldbachEntrySignal } from "../types/analysis";

type TimelineItem = {
  id: string;
  timeLabel: string;
  summary: string;
  mood: "up" | "down" | "flat";
};

type MarketAnalysisProps = {
  snapshot: AnalysisSnapshot;
  timeline: TimelineItem[];
  onOpenEntryMenu: (event: React.MouseEvent, entry: GoldbachEntrySignal) => void;
  formatNumber: (value: number, digits?: number) => string;
};

function terrainClass(kind: AnalysisSnapshot["price_terrain"][number]["kind"]): string {
  return `terrain-level ${kind}`;
}

function sessionClass(level: AnalysisSnapshot["sessions"][number]["importance"]): string {
  return `session-item ${level}`;
}

function confluenceClass(status: AnalysisSnapshot["confluence"][number]["status"]): string {
  if (status === "bullish") return "signal bullish";
  if (status === "bearish") return "signal bearish";
  return "signal neutral";
}

export default function MarketAnalysis({ snapshot, timeline, onOpenEntryMenu, formatNumber }: MarketAnalysisProps) {
  return (
    <>
      <section className="panel">
        <div className="sec-title">1 · Price Terrain</div>
        <div className="terrain">
          {snapshot.price_terrain.map((level) => (
            <div key={`${level.zone}-${level.kind}`} className={terrainClass(level.kind)}>
              <div className="px">{level.zone}</div>
              <div className="ds">{level.note}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="sec-title">2 · Sessions</div>
        <div className="session-grid">
          {snapshot.sessions.map((event) => (
            <article key={`${event.time_label}-${event.title}`} className={sessionClass(event.importance)}>
              <div className="time">{event.time_label}</div>
              <h4>{event.title}</h4>
              <p>{event.note}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="sec-title">Hourly Timeline Diff</div>
        <div className="timeline-list">
          {timeline.map((item) => (
            <article key={item.id} className={`timeline-item ${item.mood}`}>
              <div className="timeline-time">{item.timeLabel}</div>
              <div className="timeline-summary">{item.summary}</div>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="sec-title">3 · Confluence Matrix</div>
        <div className="confluence-list">
          {snapshot.confluence.map((item) => (
            <article key={item.name} className={confluenceClass(item.status)}>
              <div className="signal-head">
                <span>{item.name}</span>
                <strong>{item.status.toUpperCase()}</strong>
              </div>
              <p>{item.note}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="sec-title">4 · Goldbach Entry Engine</div>
        <div className="provider-grid goldbach-grid">
          <div><span>PO3 Range:</span> <strong>{formatNumber(snapshot.goldbach_range.po3_range, 0)}</strong></div>
          <div><span>Actual Range:</span> <strong>{formatNumber(snapshot.goldbach_range.actual_range)}</strong></div>
          <div><span>Main Low/High:</span> <strong>{formatNumber(snapshot.goldbach_range.range_low)} / {formatNumber(snapshot.goldbach_range.range_high)}</strong></div>
          <div><span>EQ:</span> <strong>{formatNumber(snapshot.goldbach_range.eq)}</strong></div>
          <div><span>Sub Low/High:</span> <strong>{formatNumber(snapshot.goldbach_range.sub_low)} / {formatNumber(snapshot.goldbach_range.sub_high)}</strong></div>
          <div><span>Ext Low-/High+:</span> <strong>{formatNumber(snapshot.goldbach_range.ext_low_minus)} / {formatNumber(snapshot.goldbach_range.ext_high_plus)}</strong></div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Signal</th>
                <th>Side</th>
                <th>Anchor</th>
                <th>Entry / SL</th>
                <th>TP1 / TP2 / TP3</th>
                <th>RR2</th>
                <th>Quality</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.goldbach_entries.map((entry: GoldbachEntrySignal) => (
                <tr key={`${entry.label}-${entry.anchor_level}`} onContextMenu={(event) => onOpenEntryMenu(event, entry)}>
                  <td>
                    <strong>{entry.label}</strong>
                    <div className="muted">{entry.reason}</div>
                  </td>
                  <td className={entry.side === "buy" ? "buy-txt" : "sell-txt"}>{entry.side.toUpperCase()}</td>
                  <td>{entry.anchor_level}</td>
                  <td>{formatNumber(entry.entry)} / {formatNumber(entry.stop_loss)}</td>
                  <td>{formatNumber(entry.tp1)} / {formatNumber(entry.tp2)} / {formatNumber(entry.tp3)}</td>
                  <td>{formatNumber(entry.rr2)}</td>
                  <td className={entry.score >= 80 ? "up" : entry.score >= 65 ? "nt" : "dn"}>{formatNumber(entry.score)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <div className="sec-title">5 · Limit Orders</div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Order</th>
                <th>Side</th>
                <th>Entry</th>
                <th>SL</th>
                <th>Risk</th>
                <th>TP1 / TP2 / TP3</th>
                <th>RR1 / RR2 / RR3</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.limit_orders.map((order) => (
                <tr key={order.label}>
                  <td>{order.label}</td>
                  <td className={order.side === "buy" ? "buy-txt" : "sell-txt"}>{order.side.toUpperCase()}</td>
                  <td>{formatNumber(order.entry)}</td>
                  <td>{formatNumber(order.stop_loss)}</td>
                  <td>${formatNumber(order.risk_usd)}</td>
                  <td>
                    {formatNumber(order.tp1)} / {formatNumber(order.tp2)} / {formatNumber(order.tp3)}
                  </td>
                  <td>
                    {formatNumber(order.rr1)} / {formatNumber(order.rr2)} / {formatNumber(order.rr3)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <div className="sec-title">Score Breakdown</div>
        <ul className="score-list">
          {Object.entries(snapshot.score_breakdown).map(([key, value]) => (
            <li key={key}>
              <span>{key}</span>
              <strong className={value > 0 ? "up" : value < 0 ? "dn" : "nt"}>{value > 0 ? `+${formatNumber(value)}` : formatNumber(value)}</strong>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
