import { useEffect, useState } from 'react';
import { BarChart3, TrendingUp, TrendingDown, Target } from 'lucide-react';

const API_BASE = '/api/v1';

interface HistoryIPO {
  ipo_name: string;
  ipo_code: string;
  listing_date: string;
  predicted_rating: string;
  dark_pool_change: number;
  first_day_change: number;
  lottery_rate: number;
  correct: boolean;
}

interface Accuracy {
  total: number;
  correct: number;
  accuracy_rate: number;
  week: string;
}

export default function HistoryPage() {
  const [history, setHistory] = useState<HistoryIPO[]>([]);
  const [accuracy, setAccuracy] = useState<Accuracy | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [historyRes, accuracyRes] = await Promise.all([
          fetch(`${API_BASE}/history`),
          fetch(`${API_BASE}/history/accuracy`),
        ]);
        if (historyRes.ok) setHistory(await historyRes.json());
        if (accuracyRes.ok) setAccuracy(await accuracyRes.json());
      } catch (err) {
        console.error('Failed to fetch history:', err);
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

  const avgFirstDay = history.length > 0
    ? (history.reduce((s, h) => s + h.first_day_change, 0) / history.length).toFixed(1)
    : '0';

  return (
    <div className="space-y-8">
      <div className="animate-fade-in-up">
        <h2 className="text-2xl font-display font-bold text-white">历史回测</h2>
        <p className="text-sm text-[var(--text-secondary)] mt-1">追踪分析过的新股实际表现，验证策略准确率</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 animate-fade-in-up">
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-3">
            <BarChart3 className="w-4 h-4 text-gold-400" />
            <span className="text-xs text-[var(--text-muted)] font-medium uppercase">已分析新股</span>
          </div>
          <p className="text-2xl font-bold font-display text-white">{history.length}</p>
        </div>
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-3">
            <TrendingUp className="w-4 h-4 text-gold-400" />
            <span className="text-xs text-[var(--text-muted)] font-medium uppercase">平均首日涨幅</span>
          </div>
          <p className={`text-2xl font-bold font-display ${Number(avgFirstDay) >= 0 ? 'text-green-400' : 'text-red-400'}`}>
            {avgFirstDay}%
          </p>
        </div>
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-3">
            <Target className="w-4 h-4 text-gold-400" />
            <span className="text-xs text-[var(--text-muted)] font-medium uppercase">策略准确率</span>
          </div>
          <p className="text-2xl font-bold font-display text-white">
            {accuracy ? `${(accuracy.accuracy_rate * 100).toFixed(0)}%` : '-'}
          </p>
          {accuracy && (
            <p className="text-xs text-[var(--text-muted)] mt-1">({accuracy.correct}/{accuracy.total})</p>
          )}
        </div>
      </div>

      {/* History Table */}
      <div className="glass-card overflow-hidden animate-fade-in-up">
        <div className="px-6 py-4 border-b border-[var(--border-color)]">
          <h3 className="font-display font-semibold text-white">新股实际表现追踪</h3>
        </div>
        {history.length === 0 ? (
          <div className="p-12 text-center">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-navy-800 flex items-center justify-center">
              <BarChart3 className="w-8 h-8 text-gold-400/40" />
            </div>
            <p className="text-white font-medium">暂无回测数据</p>
            <p className="text-xs text-[var(--text-muted)] mt-1">
              新股上市后会自动记录暗盘和首日表现
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="ipo-table w-full">
              <thead>
                <tr>
                  <th>新股名称</th>
                  <th>上市日期</th>
                  <th>策略评级</th>
                  <th>暗盘涨跌</th>
                  <th>首日涨跌</th>
                  <th>中签率</th>
                  <th>预测准确</th>
                </tr>
              </thead>
              <tbody>
                {history.map((item, i) => (
                  <tr key={i} className="animate-fade-in-up" style={{ animationDelay: `${i * 80}ms` }}>
                    <td>
                      <p className="font-medium text-white">{item.ipo_name}</p>
                      <p className="text-xs text-[var(--text-muted)]">{item.ipo_code}</p>
                    </td>
                    <td className="text-sm text-[var(--text-secondary)]">{item.listing_date}</td>
                    <td>
                      <span className={`text-xs px-2 py-1 rounded ${
                        item.predicted_rating === '全力融资申购' ? 'bg-green-500/10 text-green-400' :
                        item.predicted_rating === '现金一手铺开' ? 'bg-blue-500/10 text-blue-400' :
                        item.predicted_rating === '谨慎参与/白嫖' ? 'bg-yellow-500/10 text-yellow-400' :
                        'bg-red-500/10 text-red-400'
                      }`}>
                        {item.predicted_rating}
                      </span>
                    </td>
                    <td>
                      <span className={`flex items-center gap-1 text-sm font-medium ${
                        item.dark_pool_change >= 0 ? 'text-green-400' : 'text-red-400'
                      }`}>
                        {item.dark_pool_change >= 0 ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                        {item.dark_pool_change >= 0 ? '+' : ''}{item.dark_pool_change}%
                      </span>
                    </td>
                    <td>
                      <span className={`flex items-center gap-1 text-sm font-medium ${
                        item.first_day_change >= 0 ? 'text-green-400' : 'text-red-400'
                      }`}>
                        {item.first_day_change >= 0 ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                        {item.first_day_change >= 0 ? '+' : ''}{item.first_day_change}%
                      </span>
                    </td>
                    <td className="text-sm text-[var(--text-secondary)]">{item.lottery_rate}%</td>
                    <td>
                      {item.correct ? (
                        <span className="text-green-400 text-sm font-medium">✓ 准确</span>
                      ) : (
                        <span className="text-red-400 text-sm font-medium">✗ 偏差</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}