import type { AnalysisSnapshot } from "../types/analysis";

type TradingSetupProps = {
  snapshot: AnalysisSnapshot;
  formatNumber: (value: number, digits?: number) => string;
};

function tradeFilterClass(filter: AnalysisSnapshot["trading_intelligence"]["trade_filter"]): string {
  if (filter === "ACTIVE") return "up";
  if (filter === "CAUTION") return "nt";
  return "dn";
}

function intelBandClass(band: AnalysisSnapshot["trading_intelligence"]["probability_engine"]["confidence_band"]): string {
  if (band === "HIGH") return "dependency-badge hi";
  if (band === "MED") return "dependency-badge medhi";
  return "dependency-badge weak";
}

export default function TradingSetup({ snapshot, formatNumber }: TradingSetupProps) {
  return (
    <>
      <section className="panel">
        <div className="sec-title">Trading Intelligence</div>
        <div className="dependency-row">
          <span>Overall Score / Threshold</span>
          <strong>
            {formatNumber(snapshot.trading_intelligence.overall_score)} / {formatNumber(snapshot.trading_intelligence.no_trade_threshold)}
          </strong>
        </div>
        <div className="dependency-row">
          <span>Trade Filter</span>
          <strong className={tradeFilterClass(snapshot.trading_intelligence.trade_filter)}>
            {snapshot.trading_intelligence.trade_filter}
          </strong>
        </div>
        {snapshot.trading_intelligence.no_trade_reason ? (
          <p className="muted intel-note">{snapshot.trading_intelligence.no_trade_reason}</p>
        ) : null}
        <div className="grid-two">
          <article className="panel intel-card">
            <div className="intel-head">
              <span>Market Structure</span>
              <strong className="nt">{snapshot.trading_intelligence.market_structure.regime.toUpperCase()}</strong>
            </div>
            <div className="dependency-row">
              <span>Alignment</span>
              <strong>{formatNumber(snapshot.trading_intelligence.market_structure.alignment_score)}%</strong>
            </div>
            <div className="dependency-row">
              <span>CHoCH / Sweep</span>
              <strong>
                {snapshot.trading_intelligence.market_structure.choch_state.toUpperCase()} / {snapshot.trading_intelligence.market_structure.sweep_state.toUpperCase()}
              </strong>
            </div>
            <p className="muted intel-note">{snapshot.trading_intelligence.market_structure.narrative}</p>
          </article>

          <article className="panel intel-card">
            <div className="intel-head">
              <span>Liquidity</span>
              <strong className="nt">{snapshot.trading_intelligence.liquidity.nearest_side.toUpperCase()}</strong>
            </div>
            <div className="dependency-row">
              <span>Pool Above / Below</span>
              <strong>
                {formatNumber(snapshot.trading_intelligence.liquidity.pool_above_points)} / {formatNumber(snapshot.trading_intelligence.liquidity.pool_below_points)} pts
              </strong>
            </div>
            <div className="dependency-row">
              <span>Premium / Discount</span>
              <strong>
                {snapshot.trading_intelligence.liquidity.premium_zone} / {snapshot.trading_intelligence.liquidity.discount_zone}
              </strong>
            </div>
            <p className="muted intel-note">{snapshot.trading_intelligence.liquidity.narrative}</p>
          </article>
        </div>

        <article className="panel intel-card">
          <div className="intel-head">
            <span>Setup Generator</span>
            <strong className="up">ACTIVE</strong>
          </div>
          <div className="dependency-row">
            <span>Primary</span>
            <strong>{snapshot.trading_intelligence.setup_generator.primary_setup}</strong>
          </div>
          <div className="dependency-row">
            <span>Secondary</span>
            <strong>{snapshot.trading_intelligence.setup_generator.secondary_setup}</strong>
          </div>
          <div className="dependency-row">
            <span>Trigger</span>
            <strong>{snapshot.trading_intelligence.setup_generator.trigger}</strong>
          </div>
          <div className="dependency-row">
            <span>Invalidation</span>
            <strong>{snapshot.trading_intelligence.setup_generator.invalidation}</strong>
          </div>
          <p className="muted intel-note">{snapshot.trading_intelligence.setup_generator.execution_note}</p>
        </article>
      </section>
    </>
  );
}
