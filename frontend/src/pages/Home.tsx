import { useEffect } from 'react';
import { TrendingUp, DollarSign, BarChart3, Activity } from 'lucide-react';
import { useIPOStore } from '../store/ipoStore';
import StatCard from '../components/StatCard';
import IPOCard from '../components/IPOCard';
import HeatTag from '../components/HeatTag';

export default function Home() {
  const { ipos, loading, error, fetchIPOs } = useIPOStore();

  useEffect(() => {
    fetchIPOs();
  }, [fetchIPOs]);

  const activeIPOs = ipos.filter(i => i.status === 'subscribing');
  const upcomingIPOs = ipos.filter(i => i.status === 'listing');
  const avgMargin = ipos.length > 0
    ? (ipos.reduce((s, i) => s + i.margin_ratio, 0) / ipos.length).toFixed(1)
    : '0';

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="animate-fade-in-up">
        <h2 className="text-2xl font-display font-bold text-white">新股看板</h2>
        <p className="text-sm text-[var(--text-secondary)] mt-1">实时跟踪港股新股招股动态与市场热度</p>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="正在招股"
          value={activeIPOs.length}
          icon={<Activity className="w-4 h-4" />}
          trend={activeIPOs.length > 0 ? `+${activeIPOs.length} 今日` : undefined}
        />
        <StatCard
          label="即将上市"
          value={upcomingIPOs.length}
          icon={<TrendingUp className="w-4 h-4" />}
        />
        <StatCard
          label="平均超购"
          value={avgMargin + 'x'}
          icon={<BarChart3 className="w-4 h-4" />}
          trend={Number(avgMargin) > 50 ? '+ 火热' : '- 平淡'}
        />
        <StatCard
          label="总募资额"
          value={`HK$${(ipos.reduce((s, i) => s + (i.fundraising_amount || 0), 0) / 1e8).toFixed(1)}亿`}
          icon={<DollarSign className="w-4 h-4" />}
        />
      </div>

      {/* Active IPOs Table */}
      <div className="glass-card overflow-hidden animate-fade-in-up">
        <div className="px-6 py-4 border-b border-[var(--border-color)] flex items-center justify-between">
          <h3 className="font-display font-semibold text-white">
            当前招股新股
            {activeIPOs.length > 0 && (
              <span className="ml-2 text-xs font-normal text-[var(--text-muted)]">
                更新于 {new Date().toLocaleTimeString('zh-CN', { hour12: false })}
              </span>
            )}
          </h3>
          {activeIPOs.length > 0 && (
            <span className="text-xs text-gold-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-gold-400 animate-pulse-glow" />
              实时监控中
            </span>
          )}
        </div>
        {loading ? (
          <div className="p-12 text-center">
            <div className="inline-block w-6 h-6 border-2 border-gold-400/30 border-t-gold-400 rounded-full animate-spin" />
            <p className="text-sm text-[var(--text-muted)] mt-3">加载新股数据...</p>
          </div>
        ) : error ? (
          <div className="p-12 text-center">
            <p className="text-sm text-red-400">数据加载失败: {error}</p>
            <p className="text-xs text-[var(--text-muted)] mt-2">请确保后端服务已启动 (localhost:8000)</p>
          </div>
        ) : ipos.length === 0 ? (
          <div className="p-12 text-center">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-navy-800 flex items-center justify-center">
              <BarChart3 className="w-8 h-8 text-gold-400/40" />
            </div>
            <p className="text-white font-medium">暂无新股数据</p>
            <p className="text-xs text-[var(--text-muted)] mt-1">
              正在等待数据源更新，或启动后端API服务获取数据
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="ipo-table w-full">
              <thead>
                <tr>
                  <th>新股名称</th>
                  <th>入场费(HKD)</th>
                  <th>孖展超购</th>
                  <th>热度</th>
                  <th>板块</th>
                  <th>状态</th>
                  <th className="text-right">操作</th>
                </tr>
              </thead>
              <tbody>
                {ipos.map((ipo, i) => (
                  <IPOCard key={ipo.id} ipo={ipo} index={i} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Quick Guideline */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 animate-fade-in-up">
        <div className="glass-card p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-red-500/10 flex items-center justify-center flex-shrink-0">
            <span className="text-red-400 font-bold text-lg">H</span>
          </div>
          <div>
            <p className="text-xs text-[var(--text-muted)] font-medium uppercase">火热标签</p>
            <p className="text-sm text-white mt-0.5">超购 &gt;100倍，确定性高</p>
          </div>
        </div>
        <div className="glass-card p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-orange-500/10 flex items-center justify-center flex-shrink-0">
            <span className="text-orange-400 font-bold text-lg">M</span>
          </div>
          <div>
            <p className="text-xs text-[var(--text-muted)] font-medium uppercase">热标签</p>
            <p className="text-sm text-white mt-0.5">超购 50-100倍，值得参与</p>
          </div>
        </div>
        <div className="glass-card p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-slate-500/10 flex items-center justify-center flex-shrink-0">
            <span className="text-slate-400 font-bold text-lg">C</span>
          </div>
          <div>
            <p className="text-xs text-[var(--text-muted)] font-medium uppercase">冷清标签</p>
            <p className="text-sm text-white mt-0.5">超购 &lt;15倍，谨慎参与</p>
          </div>
        </div>
      </div>
    </div>
  );
}