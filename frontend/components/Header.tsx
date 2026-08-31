type HeaderProps = {
  symbol: string;
  generatedLabel: string;
  feedClass: string;
  feedLabel: string;
  providerSource?: string;
  overallScore: number;
  tradeFilter: "ACTIVE" | "CAUTION" | "NO-TRADE";
};

function num(value: number, digits = 2): string {
  return value.toFixed(digits);
}

function tradeFilterClass(filter: HeaderProps["tradeFilter"]): string {
  if (filter === "ACTIVE") return "dependency-badge hi";
  if (filter === "CAUTION") return "dependency-badge medhi";
  return "dependency-badge weak";
}

export default function Header({
  symbol,
  generatedLabel,
  feedClass,
  feedLabel,
  providerSource,
  overallScore,
  tradeFilter,
}: HeaderProps) {
  return (
    <header className="header">
      <div className="header-top">GOLD COMMAND AI · NEXT DASHBOARD</div>
      <div className="header-sub">
        {symbol} · Updated {generatedLabel} · Rule Engine Active
      </div>
      <div className="header-status">
        <span className={feedClass}>{feedLabel}</span>
        {providerSource ? <span className="header-source">{providerSource}</span> : null}
        <span
          className={`ti-score-badge ${overallScore >= 60 ? "up" : overallScore >= 40 ? "nt" : "dn"}`}
        >
          TI {num(overallScore)}
        </span>
        <span className={tradeFilterClass(tradeFilter)}>{tradeFilter}</span>
      </div>
    </header>
  );
}
