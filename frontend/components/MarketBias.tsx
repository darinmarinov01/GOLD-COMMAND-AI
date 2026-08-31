import type { AnalysisSnapshot } from "../types/analysis";
import ConfidenceBadge from "../components/ConfidenceBadge";

type MarketBiasProps = {
  snapshot: AnalysisSnapshot;
  formatNumber: (value: number, digits?: number) => string;
};

function verdictClass(verdict: AnalysisSnapshot["verdict"]): string {
  if (verdict === "buy") return "badge buy";
  if (verdict === "sell") return "badge sell";
  return "badge wait";
}

export default function MarketBias({ snapshot, formatNumber }: MarketBiasProps) {
  return (
    <section className="kpis">
      <article className="kpi">
        <div className="k">Bias</div>
        <div className="v blue">{snapshot.bias.toUpperCase()}</div>
      </article>
      <article className="kpi">
        <div className="k">Verdict</div>
        <div className={verdictClass(snapshot.verdict)}>{snapshot.verdict.toUpperCase()}</div>
      </article>
      <article className="kpi">
        <div className="k">Confidence</div>
        <div className="v amber"><ConfidenceBadge confidenceScore={snapshot.confidence} /></div>
      </article>
      <article className="kpi">
        <div className="k">Direction</div>
        <div className="v">{snapshot.setup.direction.toUpperCase()}</div>
      </article>
      <article className="kpi">
        <div className="k">Entry</div>
        <div className="v">{formatNumber(snapshot.setup.entry)}</div>
      </article>
      <article className="kpi">
        <div className="k">RR</div>
        <div className="v green">1:{formatNumber(snapshot.setup.rr)}</div>
      </article>
    </section>
  );
}
