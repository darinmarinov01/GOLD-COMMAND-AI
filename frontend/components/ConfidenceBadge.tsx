
type ConfidenceBadgeProps = {
  confidenceScore: number;
};

export default function ConfidenceBadge({ confidenceScore }: ConfidenceBadgeProps) {
let level = "low";

  if (confidenceScore >= 80) {
    level = "high";
  } else if (confidenceScore >= 60) {
    level = "medium";
  } else {
    level = "low";
  }
  return (
    <div className={`confidence-badge confidence-badge--${level}`}>
        <span>{confidenceScore.toFixed(2)}% ({level})</span>
    </div>
  );
}
