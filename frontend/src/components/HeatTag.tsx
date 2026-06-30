interface HeatTagProps {
  level: string;
}

const config: Record<string, { label: string; color: string; bg: string }> = {
  火热: { label: '火热', color: 'text-red-400', bg: 'bg-red-500/10 border-red-500/20' },
  热: { label: '热', color: 'text-orange-400', bg: 'bg-orange-500/10 border-orange-500/20' },
  温和: { label: '温和', color: 'text-yellow-400', bg: 'bg-yellow-500/10 border-yellow-500/20' },
  冷清: { label: '冷清', color: 'text-slate-400', bg: 'bg-slate-500/10 border-slate-500/20' },
};

export default function HeatTag({ level }: HeatTagProps) {
  const c = config[level] || config.冷清;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${c.color} ${c.bg}`}>
      <span className={`w-1.5 h-1.5 rounded-full mr-1.5 ${c.color.replace('text-', 'bg-')}`} />
      {c.label}
    </span>
  );
}