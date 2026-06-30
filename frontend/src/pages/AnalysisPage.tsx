import { useParams, Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import {
  ArrowLeft,
  TrendingUp,
  AlertTriangle,
  DollarSign,
  Shield,
  Calculator,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import HeatTag from '../components/HeatTag';
import type { IPOItem, IPOAnalysis } from '../store/ipoStore';

const API_BASE = '/api/v1';

// Rating display config
const ratingConfig: Record<string, { label: string; color: string; bg: string }> = {
  '全力融资申购': { label: '全力融资申购', color: 'text-green-400', bg: 'bg-green-500/10 border-green-500/20' },
  '现金一手铺开': { label: '现金一手铺开', color: 'text-blue-400', bg: 'bg-blue-500/10 border-blue-500/20' },
  '谨慎参与/白嫖': { label: '谨慎参与/白嫖', color: 'text-yellow-400', bg: 'bg-yellow-500/10 border-yellow-500/20' },
  '放弃申购': { label: '放弃申购', color: 'text-red-400', bg: 'bg-red-500/10 border-red-500/20' },
};

const breakdownItems = [
  { key: 'cash', label: '现金认购', marginLabel: '0倍' },
  { key: 'margin_10x', label: '10倍孖展', marginLabel: '10倍' },
  { key: 'margin_20x', label: '20倍孖展', marginLabel: '20倍' },
];

export default function AnalysisPage() {
  const { id } = useParams();
  const [ipo, setIPO] = useState<IPOItem | null>(null);
  const [analysis, setAnalysis] = useState<IPOAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [expandedSection, setExpandedSection] = useState<string | null>('clawback');

  useEffect(() => {
    async function fetchData() {
      setLoading(true);
      try {
        const [ipoRes, analysisRes] = await Promise.all([
          fetch(`${API_BASE}/ipos/${id}`),
          fetch(`${API_BASE}/ipos/${id}/analysis`),
        ]);
        if (ipoRes.ok) setIPO(await ipoRes.json());
        if (analysisRes.ok) setAnalysis(await analysisRes.json());
      } catch (err) {
        console.error('Failed to fetch analysis data:', err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <div className="text-center">
          <div className="inline-block w-8 h-8 border-2 border-gold-400/30 border-t-gold-400 rounded-full animate-spin" />
          <p className="text-sm text-[var(--text-muted)] mt-3">加载分析数据...</p>
        </div>
      </div>
    );
  }

  if (!ipo) {
    return (
      <div className="text-center py-24">
        <p className="text-white font-medium">未找到该新股信息</p>
        <Link to="/" className="text-gold-400 text-sm mt-2 inline-block hover:underline">返回看板</Link>
      </div>
    );
  }

  const rating = ratingConfig[analysis?.rating?.level || '放弃申购'] || ratingConfig['放弃申购'];

  return (
    <div className="space-y-6">
      {/* Back link */}
      <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-[var(--text-secondary)] hover:text-gold-400 transition-colors">
        <ArrowLeft className="w-4 h-4" /> 返回看板
      </Link>

      {/* IPO Header Card */}
      <div className="glass-card p-6 animate-fade-in-up">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-2xl font-display font-bold text-white">{ipo.name}</h2>
              <HeatTag level={ipo.heat_tag} />
            </div>
            <div className="flex flex-wrap gap-4 mt-2 text-sm text-[var(--text-secondary)]">
              <span>代码: {ipo.code}</span>
              <span>招股价: HK${ipo.price_low} - HK${ipo.price_high}</span>
              <span>每手: {ipo.shares_per_lot}股</span>
              <span>入场费: HK${ipo.entry_fee.toLocaleString()}</span>
              <span>保荐人: {ipo.sponsor}</span>
            </div>
          </div>
          <div className={`px-5 py-3 rounded-xl border ${rating.bg} text-center`}>
            <p className={`text-xs font-medium ${rating.color}`}>策略评级</p>
            <p className={`text-lg font-bold font-display ${rating.color}`}>{rating.label}</p>
          </div>
        </div>
      </div>

      {/* Main Analysis Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* 1. Clawback Analysis */}
        <SectionCard
          id="clawback"
          icon={<TrendingUp className="w-4 h-4" />}
          title="回拨机制推演"
          expanded={expandedSection === 'clawback'}
          onToggle={() => setExpandedSection(expandedSection === 'clawback' ? null : 'clawback')}
        >
          {analysis ? (
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-[var(--text-secondary)]">当前超购倍数</span>
                <span className="text-sm font-bold text-white">{analysis.clawback.current_ratio.toFixed(1)}x</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-[var(--text-secondary)]">触发档位</span>
                <span className="text-sm font-medium text-gold-400">{analysis.clawback.clawback_threshold}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-[var(--text-secondary)]">回拨比例</span>
                <span className="text-sm font-bold text-white">{analysis.clawback.clawback_percentage}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-[var(--text-secondary)]">甲组可分配</span>
                <span className="text-sm font-medium text-white">{analysis.clawback.retail_shares.toLocaleString()} 手</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-[var(--text-secondary)]">预估中签率</span>
                <span className="text-sm font-bold text-gold-400">{analysis.clawback.estimated_lottery_rate}</span>
              </div>
              {/* Progress bar */}
              <div className="pt-2">
                <div className="flex justify-between text-xs text-[var(--text-muted)] mb-1">
                  <span>超购倍数进度</span>
                  <span>{Math.min(analysis.clawback.current_ratio / 100, 1) * 100}%</span>
                </div>
                <div className="w-full h-2 bg-navy-800 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-gold-500 to-gold-400 rounded-full transition-all"
                    style={{ width: `${Math.min(analysis.clawback.current_ratio / 100, 1) * 100}%` }}
                  />
                </div>
                <div className="flex justify-between text-[10px] text-[var(--text-muted)] mt-1">
                  <span>15x(30%)</span>
                  <span>50x(40%)</span>
                  <span>100x(50%)</span>
                </div>
              </div>
            </div>
          ) : (
            <p className="text-sm text-[var(--text-muted)]">等待后端分析数据</p>
          )}
        </SectionCard>

        {/* 2. Rating */}
        <SectionCard
          id="rating"
          icon={<Shield className="w-4 h-4" />}
          title="性价比与策略评级"
          expanded={expandedSection === 'rating'}
          onToggle={() => setExpandedSection(expandedSection === 'rating' ? null : 'rating')}
        >
          {analysis ? (
            <div className="space-y-3">
              <div className={`px-4 py-3 rounded-lg border ${rating.bg}`}>
                <p className={`text-sm font-bold ${rating.color}`}>{rating.label}</p>
              </div>
              <div className="space-y-2">
                <p className="text-xs text-[var(--text-muted)] font-medium uppercase">核心理由</p>
                {analysis.rating.reason.map((r, i) => (
                  <p key={i} className="text-sm text-[var(--text-secondary)] flex items-start gap-2">
                    <span className="text-gold-400 mt-0.5">•</span> {r}
                  </p>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-sm text-[var(--text-muted)]">等待后端分析数据</p>
          )}
        </SectionCard>

        {/* 3. Cost Breakdown */}
        <SectionCard
          id="cost"
          icon={<DollarSign className="w-4 h-4" />}
          title="成本与收益测算"
          expanded={expandedSection === 'cost'}
          onToggle={() => setExpandedSection(expandedSection === 'cost' ? null : 'cost')}
        >
          {analysis ? (
            <div className="space-y-3">
              {breakdownItems.map((item) => {
                const costData = analysis.cost[item.key as keyof typeof analysis.cost] || { total_cost: 0, break_even: 0 };
                return (
                  <div key={item.key} className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
                    <div>
                      <p className="text-sm text-white">{item.label}</p>
                      <p className="text-xs text-[var(--text-muted)]">孖展{item.marginLabel}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm text-white">HK${costData.total_cost.toLocaleString()}</p>
                      <p className={`text-xs ${costData.break_even < 10 ? 'text-green-400' : 'text-red-400'}`}>
                        打和点: +{costData.break_even.toFixed(1)}%
                      </p>
                    </div>
                  </div>
                );
              })}
              {/* Interactive hint */}
              <div className="flex items-center gap-2 mt-2 p-2 rounded bg-gold-500/5">
                <Calculator className="w-3 h-3 text-gold-400/60" />
                <span className="text-[10px] text-[var(--text-muted)]">基于融资利率 3.98%，手续费 HK$100 估算</span>
              </div>
            </div>
          ) : (
            <p className="text-sm text-[var(--text-muted)]">等待后端分析数据</p>
          )}
        </SectionCard>

        {/* 4. Risk Warning */}
        <SectionCard
          id="risk"
          icon={<AlertTriangle className="w-4 h-4" />}
          title="风险警示"
          expanded={expandedSection === 'risk'}
          onToggle={() => setExpandedSection(expandedSection === 'risk' ? null : 'risk')}
        >
          {analysis ? (
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-[var(--text-secondary)]">保荐人历史破发率</span>
                <span className="text-sm font-bold text-red-400">{analysis.risk.sponsor_break_rate}</span>
              </div>
              <div>
                <p className="text-xs text-[var(--text-muted)] font-medium uppercase mb-2">行业风险</p>
                {analysis.risk.sector_risk.map((r, i) => (
                  <p key={i} className="text-sm text-[var(--text-secondary)] flex items-start gap-2">
                    <span className="text-red-400 mt-0.5">⚠</span> {r}
                  </p>
                ))}
              </div>
              <div>
                <p className="text-xs text-[var(--text-muted)] font-medium uppercase mb-2">市场风险</p>
                {analysis.risk.market_risk.map((r, i) => (
                  <p key={i} className="text-sm text-[var(--text-secondary)] flex items-start gap-2">
                    <span className="text-yellow-400 mt-0.5">!</span> {r}
                  </p>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-sm text-[var(--text-muted)]">等待后端分析数据</p>
          )}
        </SectionCard>
      </div>

      {/* Cost Calculator */}
      <div className="glass-card p-6 animate-fade-in-up">
        <div className="flex items-center gap-2 mb-4">
          <Calculator className="w-4 h-4 text-gold-400" />
          <h3 className="font-display font-semibold text-white">成本计算器 (交互式)</h3>
        </div>
        <p className="text-xs text-[var(--text-muted)]">
          调整融资倍数和利率参数，实时计算打和点。此功能将在下一版本中提供完整的交互式计算。
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
          {breakdownItems.slice(1).map((item) => {
            const costData = analysis?.cost[item.key as keyof typeof analysis.cost] || { total_cost: 0, break_even: 0 };
            return (
              <div key={item.key} className="p-4 rounded-lg bg-navy-800/50 border border-white/5">
                <p className="text-sm font-medium text-white">{item.label}</p>
                <p className="text-2xl font-bold font-display text-gold-400 mt-2">{costData.break_even.toFixed(1)}%</p>
                <p className="text-xs text-[var(--text-muted)]">打和点</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// Section Card Component
function SectionCard({
  id,
  icon,
  title,
  children,
  expanded,
  onToggle,
}: {
  id: string;
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
  expanded: boolean;
  onToggle: () => void;
}) {
  return (
    <div className="glass-card animate-fade-in-up">
      <button
        onClick={onToggle}
        className="w-full flex items-center justify-between p-5 hover:bg-white/[0.02] transition-colors"
      >
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gold-500/10 flex items-center justify-center text-gold-400">
            {icon}
          </div>
          <h3 className="font-display font-semibold text-white">{title}</h3>
        </div>
        {expanded ? <ChevronUp className="w-4 h-4 text-[var(--text-muted)]" /> : <ChevronDown className="w-4 h-4 text-[var(--text-muted)]" />}
      </button>
      {expanded && <div className="px-5 pb-5">{children}</div>}
    </div>
  );
}