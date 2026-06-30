import { create } from 'zustand';

export interface IPOItem {
  id: number;
  name: string;
  code: string;
  price_low: number;
  price_high: number;
  shares_per_lot: number;
  entry_fee: number;
  subscription_start: string;
  subscription_end: string;
  listing_date: string;
  sponsor: string;
  cornerstone: string;
  margin_ratio: number;
  cash_ratio: number;
  data_source: string;
  data_timestamp: string;
  sector: string;
  heat_tag: string;
  strategy_rating: string;
  status: string;
  fundraising_amount: number;
}

export interface IPOAnalysis {
  ipo_id: number;
  clawback: {
    current_ratio: number;
    clawback_threshold: string;
    clawback_percentage: number;
    retail_shares: number;
    institutional_shares: number;
    estimated_lottery_rate: string;
  };
  rating: {
    level: string;
    reason: string[];
  };
  cost: {
    cash: { total_cost: number; break_even: number };
    margin_10x: { total_cost: number; break_even: number };
    margin_20x: { total_cost: number; break_even: number };
  };
  risk: {
    sponsor_break_rate: string;
    sector_risk: string[];
    market_risk: string[];
  };
}

export interface MarketInsight {
  sector_linking: { sector: string; ipos: string[]; analysis: string }[];
  glossary: { signal: string; meaning: string }[];
  fund_allocation: { ipo: string; strategy: string; allocation: number }[];
}

export interface HistoryItem {
  ipo_name: string;
  ipo_code: string;
  listing_date: string;
  predicted_rating: string;
  dark_pool_change: number;
  first_day_change: number;
  lottery_rate: number;
  correct: boolean;
}

interface IPOStore {
  ipos: IPOItem[];
  loading: boolean;
  error: string | null;
  fetchIPOs: () => Promise<void>;
  fetchActiveIPOs: () => Promise<void>;
}

const API_BASE = '/api/v1';

export const useIPOStore = create<IPOStore>((set) => ({
  ipos: [],
  loading: false,
  error: null,
  fetchIPOs: async () => {
    set({ loading: true, error: null });
    try {
      const res = await fetch(`${API_BASE}/ipos/mock`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      set({ ipos: data, loading: false });
    } catch (err) {
      set({ error: (err as Error).message, loading: false });
    }
  },
  fetchActiveIPOs: async () => {
    set({ loading: true, error: null });
    try {
      const res = await fetch(`${API_BASE}/ipos/mock`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      set({ ipos: data, loading: false });
    } catch (err) {
      set({ error: (err as Error).message, loading: false });
    }
  },
}));