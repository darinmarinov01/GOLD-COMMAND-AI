import type { ProviderStatus } from "../types/analysis";

type GoldPriceCardProps = {
  heroPriceLabel: string;
  executiveSummary: string;
  heroSource: string;
  heroIsLive: boolean;
  providerStatus: ProviderStatus | null;
  formatNumber: (value: number, digits?: number) => string;
};

export default function GoldPriceCard({
  heroPriceLabel,
  executiveSummary,
  heroSource,
  heroIsLive,
  providerStatus,
  formatNumber,
}: GoldPriceCardProps) {
  return (
    <>
      <section className="hero">
        <div className="hero-label">Current Price</div>
        <div className="hero-price">{heroPriceLabel}</div>
        <div className="hero-note">{executiveSummary}</div>
        <div className="hero-note">
          Source: {heroSource} · {heroIsLive ? "LIVE FEED" : "FALLBACK"}
        </div>
      </section>

      <section className="panel provider-panel">
        <div className="sec-title">Provider Status</div>
        {providerStatus ? (
          <div className="provider-grid">
            <div><span>Configured:</span> <strong>{providerStatus.configured_provider.toUpperCase()}</strong></div>
            <div><span>Active Source:</span> <strong>{providerStatus.price_source}</strong></div>
            <div><span>Mode:</span> <strong className={providerStatus.price_live ? "up" : "dn"}>{providerStatus.price_live ? "LIVE" : "FALLBACK"}</strong></div>
            <div><span>Sampled Price:</span> <strong>{formatNumber(providerStatus.sampled_price, 5)}</strong></div>
            <div><span>Sampled At:</span> <strong>{new Date(providerStatus.sampled_at).toLocaleString("bg-BG", { timeZone: "Europe/Sofia" })}</strong></div>
            <div>
              <span>Manual Override:</span>{" "}
              <strong className={providerStatus.manual_override_active ? "up" : "nt"}>
                {providerStatus.manual_override_active ? `ON (${providerStatus.manual_override_price})` : "OFF"}
              </strong>
            </div>
          </div>
        ) : (
          <p className="muted">Provider status is loading...</p>
        )}
      </section>
    </>
  );
}
