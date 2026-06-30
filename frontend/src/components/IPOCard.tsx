import { Link } from 'react-router-dom';
import { ChevronRight, TrendingUp, AlertTriangle, DollarSign, Shield } from 'lucide-react';
import HeatTag from './HeatTag';
import type { IPOItem } from '../store/ipoStore';

const statusConfig: Record<string, { label: string; color: string }> = {
  subscribing: { label: '招股中', color: 'text-blue-400' },
  priced: { label: '已定价', color: 'text-purple-400' },
  listing: { label: '即将上市', color: 'text-gold-400' },
  listed: { label: '已上市', color: 'text-green-400' },
};

export default function IPOCard({ ipo, index }: { ipo: IPOItem; index: number }) {
  const st = statusConfig[ipo.status] || statusConfig.subscribing;

  const heatToRatingColor: Record<string, string> = {
    火热: 'text-gold-400',
    热: 'text-orange-400',
    温和: 'text-yellow-400',
    冷清: 'text-slate-400',
  };

  return (
    <tr className="animate-fade-in-up group" style={{ animationDelay: `${index * 80}ms` }}>
      <td>
        <Link to={`/analysis/${ipo.id}`} className="flex items-center gap-3 hover:text-gold-400 transition-colors">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-navy-700 to-navy-800 flex items-center justify-center text-xs font-bold text-gold-400 border border-gold-500/10">
            {ipo.code.slice(-2)}
          </div>
          <div>
            <p className="font-medium text-white group-hover:text-gold-400 transition-colors">{ipo.name}</p>
            <p className="text-xs text-[var(--text-muted)]">{ipo.code}</p>
          </div>
        </Link>
      </td>
      <td className="text-[var(--text-secondary)]">{ipo.entry_fee?.toLocaleString() || '-'}</td>
      <td>
        <span className={`text-sm font-medium ${heatToRatingColor[ipo.heat_tag] || 'text-slate-400'}`}>
          {ipo.margin_ratio > 0 ? `${ipo.margin_ratio.toFixed(1)}x` : '-'}
        </span>
      </td>
      <td><HeatTag level={ipo.heat_tag} /></td>
      <td>{ipo.sector || '-'}</td>
      <td>
        <span className={`text-xs font-medium ${st.color}`}>{st.label}</span>
        {ipo.listing_date && (
          <span className="text-xs text-[var(--text-muted)] block">{ipo.listing_date}</span>
        )}
      </td>
      <td className="text-right">
        <Link
          to={`/analysis/${ipo.id}`}
          className="inline-flex items-center gap-1 text-xs font-medium text-gold-400 hover:text-gold-300 opacity-0 group-hover:opacity-100 transition-all"
        >
          分析 <ChevronRight className="w-3 h-3" />
        </Link>
      </td>
    </tr>
  );
}