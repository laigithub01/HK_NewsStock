# 港股打新策略分析网站 - 技术架构文档

## 1. 架构设计

```mermaid
flowchart TD
    subgraph 前端层["前端层 (React SPA)"]
        A1["用户浏览器"]
        A2["Vite开发服务器"]
    end
    
    subgraph 网关层["网关层 (Nginx)"]
        B1["反向代理"]
        B2["静态资源缓存"]
        B3["API路由"]
    end
    
    subgraph 后端层["后端层 (FastAPI)"]
        C1["API路由层"]
        C2["分析引擎"]
        C3["数据抓取调度器"]
        C4["认证/中间件"]
    end
    
    subgraph 数据层["数据层"]
        D1["PostgreSQL数据库"]
        D2["Redis缓存"]
    end
    
    subgraph 外部服务["外部数据源"]
        E1["智通财经"]
        E2["新浪财经"]
        E3["东方财富/捷利交易宝"]
        E4["港交所披露易"]
    end

    A1 <--> B1
    B1 <--> C1
    B1 --> A2
    C1 --> D1
    C1 --> D2
    C3 --> E1
    C3 --> E2
    C3 --> E3
    C3 --> E4
    C3 --> D1
    C2 --> D1
```

## 2. 技术选型

| 层级 | 技术 | 版本 | 说明 |
|------|------|------|------|
| 前端框架 | React | 18.x | SPA单页应用 |
| 构建工具 | Vite | 5.x | 快速开发服务器与构建 |
| CSS框架 | Tailwind CSS | 3.x | 原子化样式 |
| 路由 | React Router | 6.x | 客户端路由 |
| 图表 | Chart.js + react-chartjs-2 | 最新 | 数据可视化 |
| 状态管理 | React Context + useReducer | - | 轻量级状态管理 |
| 后端框架 | FastAPI | 0.110.x | Python异步Web框架 |
| ORM | SQLAlchemy | 2.x | 数据库ORM |
| 数据库 | PostgreSQL | 16.x | 生产数据库 |
| 缓存 | Redis | 7.x | 数据缓存、会话管理 |
| 任务调度 | APScheduler | 3.x | 定时数据抓取任务 |
| 网页抓取 | httpx + BeautifulSoup4 | 最新 | 异步HTTP与HTML解析 |
| 部署 | Docker + docker-compose | 最新 | 容器化部署 |
| 反向代理 | Nginx | 1.26.x | 静态文件+API代理 |

## 3. 路由定义

### 3.1 前端路由

| 路径 | 页面 | 说明 |
|------|------|------|
| / | 首页/看板 | 新股概览表、市场统计、情绪仪表 |
| /analysis/:ipoId | 策略分析页 | 个股四维度深度分析 |
| /insights | 市场洞察页 | 板块联动、资金规划、情绪词典 |
| /history | 历史回测页 | 上市表现追踪、策略准确率 |

### 3.2 后端API路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/ipos | 获取新股列表(支持分页/筛选) |
| GET | /api/v1/ipos/active | 获取当前正在招股的新股 |
| GET | /api/v1/ipos/upcoming | 获取即将上市的新股 |
| GET | /api/v1/ipos/:id | 获取新股详细信息 |
| GET | /api/v1/ipos/:id/analysis | 获取个股策略分析 |
| GET | /api/v1/insights/market | 获取市场洞察数据 |
| GET | /api/v1/insights/sector | 获取板块联动分析 |
| GET | /api/v1/insights/glossary | 获取情绪词典 |
| GET | /api/v1/history | 获取历史上市表现 |
| GET | /api/v1/history/accuracy | 获取策略准确率统计 |
| POST | /api/v1/admin/data/refresh | 手动触发数据抓取(管理员) |
| GET | /api/v1/stats/summary | 获取首页统计摘要数据 |

## 4. API接口定义

### 4.1 新股列表响应格式

```typescript
// IPO list item
interface IPOListItem {
  id: number;
  name: string;
  code: string;
  price_low: number;        // 招股价下限
  price_high: number;       // 招股价上限
  shares_per_lot: number;   // 每手股数
  entry_fee: number;        // 入场费
  subscription_start: string; // 招股开始日
  subscription_end: string;   // 招股结束日
  listing_date: string;     // 上市日
  sponsor: string;          // 保荐人
  cornerstone: string;      // 基石投资者
  margin_ratio: number;     // 孖展超购倍数
  cash_ratio: number;       // 现金超购倍数
  data_source: string;      // 数据来源
  data_timestamp: string;   // 数据时间
  sector: string;           // 板块
  heat_tag: '火热' | '热' | '温和' | '冷清';
  strategy_rating: '全力融资申购' | '现金一手铺开' | '谨慎参与/白嫖' | '放弃申购';
  status: 'subscribing' | 'priced' | 'listing' | 'listed';
}
```

### 4.2 策略分析响应格式

```typescript
interface IPOAnalysis {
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
    cash_cost: CostItem;
    margin_10x: CostItem;
    margin_20x: CostItem;
    break_even_points: number[];
  };
  risk: {
    sponsor_break_rate: string;
    sector_risk: string[];
    market_risk: string[];
  };
}
```

## 5. 服务端架构

```mermaid
flowchart TD
    A["FastAPI应用入口"] --> B["中间件层"]
    B --> C["路由层"]
    
    C --> D["IPOsController"]
    C --> E["AnalysisController"]
    C --> F["InsightsController"]
    C --> G["HistoryController"]
    C --> H["AdminController"]
    
    D --> I["IPOService"]
    E --> J["AnalysisService"]
    F --> K["InsightsService"]
    G --> L["HistoryService"]
    
    I --> M["IPO Repository"]
    J --> N["Analysis Repository"]
    K --> O["Insights Repository"]
    
    M --> P["PostgreSQL数据库"]
    N --> P
    O --> P
    
    Q["SchedulerService(APScheduler)"] --> R["DataFetcher"]
    R --> S["ZhitongFinance Parser"]
    R --> T["SinaFinance Parser"]
    R --> U["EastMoney Parser"]
    S --> P
    T --> P
    U --> P
```

## 6. 数据模型

### 6.1 ER图

```mermaid
erDiagram
    IPO {
        int id PK
        string name
        string code
        decimal price_low
        decimal price_high
        int shares_per_lot
        decimal entry_fee
        date subscription_start
        date subscription_end
        date listing_date
        string sponsor
        text cornerstone_info
        decimal cornerstone_ratio
        decimal margin_ratio
        decimal cash_ratio
        string data_source
        datetime data_timestamp
        decimal fundraising_amount
        string sector
        string status
        datetime created_at
        datetime updated_at
    }
    
    IPOAnalysis {
        int id PK
        int ipo_id FK
        text clawback_analysis
        string strategy_rating
        text rating_reason
        json cost_breakdown
        text risk_warnings
        datetime created_at
    }
    
    MarketInsight {
        int id PK
        date insight_date
        json sector_linking
        json fund_allocation_plan
        json sentiment_glossary
        datetime created_at
    }
    
    Historical {
        int id PK
        int ipo_id FK
        decimal dark_pool_change
        decimal first_day_change
        decimal offering_price
        decimal first_day_close
        int lottery_rate
        date listing_date
        datetime created_at
    }
    
    StrategyAccuracy {
        int id PK
        int ipo_id FK
        string predicted_rating
        string actual_result
        boolean correct
        date report_week
        datetime created_at
    }
    
    IPO ||--o| IPOAnalysis : "has"
    IPO ||--o| Historical : "tracks"
    IPO ||--o| StrategyAccuracy : "evaluated"
```

### 6.2 数据库DDL

```sql
-- IPO表
CREATE TABLE ipos (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,
    price_low DECIMAL(10,4),
    price_high DECIMAL(10,4),
    shares_per_lot INTEGER,
    entry_fee DECIMAL(10,2),
    subscription_start DATE,
    subscription_end DATE,
    listing_date DATE,
    sponsor VARCHAR(500),
    cornerstone_info TEXT,
    cornerstone_ratio DECIMAL(5,2),
    margin_ratio DECIMAL(10,2) DEFAULT 0,
    cash_ratio DECIMAL(10,2) DEFAULT 0,
    data_source VARCHAR(200),
    data_timestamp TIMESTAMP,
    fundraising_amount DECIMAL(15,2),
    sector VARCHAR(100),
    status VARCHAR(20) DEFAULT 'subscribing',
    heat_tag VARCHAR(10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- IPO分析表
CREATE TABLE ipo_analysis (
    id SERIAL PRIMARY KEY,
    ipo_id INTEGER REFERENCES ipos(id) ON DELETE CASCADE,
    clawback_analysis TEXT,
    strategy_rating VARCHAR(50),
    rating_reason TEXT,
    cost_breakdown JSONB,
    risk_warnings TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(ipo_id)
);

-- 市场洞察表
CREATE TABLE market_insights (
    id SERIAL PRIMARY KEY,
    insight_date DATE NOT NULL,
    sector_linking JSONB,
    fund_allocation_plan JSONB,
    sentiment_glossary JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 历史表现表
CREATE TABLE historical_performance (
    id SERIAL PRIMARY KEY,
    ipo_id INTEGER REFERENCES ipos(id) ON DELETE CASCADE,
    dark_pool_change DECIMAL(10,2),
    first_day_change DECIMAL(10,2),
    offering_price DECIMAL(10,4),
    first_day_close DECIMAL(10,4),
    lottery_rate DECIMAL(5,2),
    listing_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(ipo_id)
);

-- 策略准确率表
CREATE TABLE strategy_accuracy (
    id SERIAL PRIMARY KEY,
    ipo_id INTEGER REFERENCES ipos(id) ON DELETE CASCADE,
    predicted_rating VARCHAR(50),
    actual_result VARCHAR(50),
    correct BOOLEAN,
    report_week DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_ipos_status ON ipos(status);
CREATE INDEX idx_ipos_listing_date ON ipos(listing_date);
CREATE INDEX idx_ipos_sector ON ipos(sector);
CREATE INDEX idx_historical_listing_date ON historical_performance(listing_date);
CREATE INDEX idx_strategy_accuracy_week ON strategy_accuracy(report_week);
```

## 7. 部署架构

```mermaid
flowchart LR
    A["用户"] --> B["Nginx (80/443)"]
    B --> C["React静态文件"]
    B --> D["FastAPI (8000)"]
    D --> E["PostgreSQL (5432)"]
    D --> F["Redis (6379)"]
    
    subgraph Docker容器["Docker Compose"]
        C
        D
        E
        F
    end
    
    subgraph VPS["VPS服务器 (Ubuntu 22.04)"]
        Docker容器
    end
```

## 8. 数据抓取策略

| 抓取任务 | 调度频率 | 数据源URL | 解析方式 |
|---------|---------|-----------|---------|
| 招股信息更新 | 每天 09:00, 14:00 | 智通财经新股频道、新浪财经港股IPO | BeautifulSoup HTML解析 |
| 孖展倍数更新 | 招股期每天 10:00, 14:00, 16:30, 20:00 | 捷利交易宝、券商孖展统计 | HTML解析 + 备用API |
| 配发结果抓取 | 上市日 08:30 | 港交所披露易 | PDF/HTML解析 |
| 暗盘/首日数据 | 上市次日 17:00 | 各大财经网站 | HTML解析 |

## 9. 安全与性能

- **API限流**：使用Redis实现API速率限制(100次/分钟/IP)
- **CORS配置**：仅允许前端域名跨域访问
- **数据缓存**：热门API数据缓存5分钟，减少数据库查询
- **抓取频率控制**：对每个数据源请求间隔>=3秒，避免IP被封
- **错误重试**：数据抓取失败自动重试3次，间隔递增