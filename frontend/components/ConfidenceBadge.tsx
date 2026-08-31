
type MConfidenceBadgeProps = {
  confidenceScore: number;
};

export default function ConfidenceBadge({ confidenceScore }: MConfidenceBadgeProps) {
  return (
    <div className="confidence-badge">
        <span>{confidenceScore.toFixed(2)}%</span>
    </div>
  );
}
