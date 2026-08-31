import type { AnalysisSnapshot } from "../types/analysis";

type ProbabilityPanelProps = {
  snapshot: AnalysisSnapshot;
  formatNumber: (value: number, digits?: number) => string;
};

export default function ProbabilityPanel({ snapshot, formatNumber }: ProbabilityPanelProps) {
  return (
    <section className="panel">
      <div className="sec-title">Probability Engine</div>
      <div className="prob-row">
        <span>Bull</span>
        <div className="bar-bg"><div className="bar bull" style={{ width: `${snapshot.probabilities.bull}%` }} /></div>
        <span>{formatNumber(snapshot.probabilities.bull)}%</span>
      </div>
      <div className="prob-row">
        <span>Range</span>
        <div className="bar-bg"><div className="bar range" style={{ width: `${snapshot.probabilities.range}%` }} /></div>
        <span>{formatNumber(snapshot.probabilities.range)}%</span>
      </div>
      <div className="prob-row">
        <span>Bear</span>
        <div className="bar-bg"><div className="bar bear" style={{ width: `${snapshot.probabilities.bear}%` }} /></div>
        <span>{formatNumber(snapshot.probabilities.bear)}%</span>
      </div>
    </section>
  );
}
