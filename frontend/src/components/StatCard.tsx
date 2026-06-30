interface StatCardProps {
  label: string;
  value: string | number;
  trend?: string;
  icon?: React.ReactNode;
}

export default function StatCard({ label, value, trend, icon }: StatCardProps) {
  const isPositive = trend?.startsWith('+');
  return (
    <div className="glass-card p-5 animate-fade-in-up">
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs text-[var(--text-muted)] font-medium uppercase tracking-wider">{label}</span>
        {icon && <span className="text-gold-400/60">{icon}</span>}
      </div>
      <div className="flex items-end justify-between">
        <span className="text-2xl font-bold font-display text-white number-highlight">{value}</span>
        {trend && (
          <span className={`text-sm font-medium ${isPositive ? 'text-green-400' : 'text-red-400'}`}>
            {trend}
          </span>
        )}
      </div>
    </div>
  );
}