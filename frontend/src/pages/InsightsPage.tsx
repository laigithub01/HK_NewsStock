import { useEffect, useState } from 'react';
import { TrendingUp, BookOpen, Wallet, Network } from 'lucide-react';

const API_BASE = '/api/v1';

interface GlossaryItem {
  signal: string;
  meaning: string;
}

interface SectorLink {
  sector: string;
  ipos: string[];
  analysis: string;
}

interface FundAllocation {
  ipo: string;
  strategy: string;
  allocation: number;
}

export default function InsightsPage() {
  const [glossary, setGlossary] = useState<GlossaryItem[]>([]);
  const [sectorLinks, setSectorLinks] = useState<SectorLink[]>([]);
  const [fundAllocation, setFundAllocation] = useState<FundAllocation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [glossaryRes, sectorRes, fundRes] = await Promise.all([
          fetch(`${API_BASE}/insights/glossary`),
          fetch(`${API_BASE}/insights/sector`),
          fetch(`${API_BASE}/insights/market`),
        ]);
        if (glossaryRes.ok) {
          const data = await glossaryRes.json();
          setGlossary(data.glossary || []);
        }
        if (sectorRes.ok) {
          const data = await sectorRes.json();
          setSectorLinks(data.sector_linking || []);
        }
        if (fundRes.ok) {
          const data = await fundRes.json();
          setFundAllocation(data.fund_allocation || []);
        }
      } catch (err) {
        console.error('Failed to fetch insights:', err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <div className="inline-block w-8 h-8 border-2 border-gold-400/30 border-t-gold-400 rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="animate-fade-in-up">
        <h2 className="text-2xl font-display font-bold text-white">市场洞察</h2>
        <p className="text-sm text-[var(--text-secondary)] mt-1">板块联动、资金规划与市场情绪解读</p>
      </div>

      {/* Sector Linking */}
      <div className="glass-card p-6 animate-fade-in-up">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-8 h-8 rounded-lg bg-gold-500/10 flex items-center justify-center">
            <Network className="w-4 h-4 text-gold-400" />
          </div>
          <h3 className="font-display font-semibold text-white">板块联动效应</h3>
        </div>
        {sectorLinks.length === 0 ? (
          <p className="text-sm text-[var(--text-muted)]">暂无板块联动数据</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {sectorLinks.map((link, i) => (
              <div key={i} className="gradient-border p-4 rounded-xl">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-xs font-bold text-gold-400 uppercase tracking-wider">{link.sector}</span>
                </div>
                <div className="flex flex-wrap gap-2 mb-2">
                  {link.ipos.map((ipoName, j) => (
                    <span key={j} className="text-xs px-2 py-1 rounded bg-navy-800 text-white border border-white/10">
                      {ipoName}
                    </span>
                  ))}
                </div>
                <p className="text-xs text-[var(--text-secondary)]">{link.analysis}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Sentiment Glossary */}
      <div className="glass-card p-6 animate-fade-in-up">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-8 h-8 rounded-lg bg-blue-500/10 flex items-center justify-center">
            <BookOpen className="w-4 h-4 text-blue-400" />
          </div>
          <h3 className="font-display font-semibold text-white">市场情绪词典</h3>
        </div>
        {glossary.length === 0 ? (
          <p className="text-sm text-[var(--text-muted)]">暂无词条数据</p>
        ) : (
          <div className="space-y-2">
            {glossary.map((item, i) => (
              <div
                key={i}
                className="flex items-start gap-4 p-3 rounded-lg bg-navy-800/50 border border-white/5 hover:border-gold-500/20 transition-colors"
                style={{ animationDelay: `${i * 50}ms` }}
              >
                <div className="w-6 h-6 rounded-full bg-gold-500/10 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <span className="text-xs font-bold text-gold-400">{i + 1}</span>
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-white">{item.signal}</p>
                  <p className="text-xs text-[var(--text-secondary)] mt-0.5">{item.meaning}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Fund Allocation */}
      <div className="glass-card p-6 animate-fade-in-up">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-8 h-8 rounded-lg bg-green-500/10 flex items-center justify-center">
            <Wallet className="w-4 h-4 text-green-400" />
          </div>
          <h3 className="font-display font-semibold text-white">资金规划建议</h3>
        </div>
        {fundAllocation.length === 0 ? (
          <p className="text-sm text-[var(--text-muted)]">暂无资金规划数据</p>
        ) : (
          <div className="space-y-4">
            {fundAllocation.map((item, i) => (
              <div key={i} className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-white">{item.ipo}</span>
                  <span className="text-xs text-gold-400">{item.strategy}</span>
                </div>
                <div className="w-full h-2 bg-navy-800 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-gold-500 to-green-400 rounded-full transition-all"
                    style={{ width: `${item.allocation}%` }}
                  />
                </div>
                <div className="flex justify-between">
                  <span className="text-xs text-[var(--text-muted)]">占用资金</span>
                  <span className="text-xs text-white">{item.allocation}%</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}