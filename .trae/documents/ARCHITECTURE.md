# 港股打新策略分析平台 - 系统架构文档

> 版本: 1.0.0 | 更新日期: 2026-06-28

---

## 目录

1. [架构总览](#1-架构总览)
2. [项目目录结构](#2-项目目录结构)
3. [前端架构](#3-前端架构)
4. [后端架构](#4-后端架构)
5. [数据模型](#5-数据模型)
6. [API 接口规范](#6-api-接口规范)
7. [核心分析引擎](#7-核心分析引擎)
8. [部署架构](#8-部署架构)
9. [开发工作流](#9-开发工作流)
10. [运维指南](#10-运维指南)

---

## 1. 架构总览

系统采用 **前后端分离 + 容器化部署** 的经典三层架构：

- **展示层**：React SPA，通过 Vite 开发服务器或 Nginx 提供静态文件服务
- **业务层**：Python FastAPI，提供 RESTful API 和数据分析引擎
- **数据层**：SQLite（开发）/ PostgreSQL（生产）持久化存储

```
┌─────────────────────────────────────────────────────────┐
│                    用户浏览器                             │
└─────────────────┬───────────────────────────────────────┘
                  │ HTTP (80/5174)
                  ▼
┌─────────────────────────────────────────────────────────┐
│                    Nginx / Vite Proxy                    │
│           ┌─────────────────┐  ┌──────────────────┐      │
│           │  静态资源 / SPA  │  │  /api/* 反向代理  │      │
│           └─────────────────┘  └────────┬─────────┘      │
└─────────────────────────────────────────┼────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────┐
│                    FastAPI 后端服务                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────┐   │
│  │ IPO 路由  │ │ 分析路由  │ │ 洞察路由  │ │ 历史路由   │   │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └─────┬─────┘   │
│       └────────────┼─────────────┼─────────────┘         │
│                    ▼              ▼                       │
│          ┌─────────────────────────────┐                 │
│          │        分析引擎              │                 │
│          │  (回拨/评级/成本/风险)       │                 │
│          └─────────────────────────────┘                 │
└─────────────────────────┬───────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────┐
│               SQLite / PostgreSQL 数据库                 │
│           ipos | ipo_analysis | market_insights          │
│           historical_performance | strategy_accuracy      │
└─────────────────────────────────────────────────────────┘
```

---

## 2. 项目目录结构

```
d:\trae\HK_NewsStock\
│
├── .dockerignore
├── .gitignore
├── docker-compose.yml              # Docker 编排 (frontend + backend + postgres)
│
├── .trae/
│   └── documents/
│       ├── PRD.md                  # 产品需求文档
│       ├── technical-architecture.md # 技术架构原始文档
│       └── ARCHITECTURE.md         # 本文 - 系统架构综合文档
│
├── frontend/                       # React + Vite + TypeScript + Tailwind
│   ├── Dockerfile                  # 多阶段构建 (Node.js build → Nginx serve)
│   ├── package.json
│   ├── vite.config.ts              # Vite 配置 (含 API 代理)
│   ├── tailwind.config.js          # 自定义主题色 (navy + gold)
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── main.tsx                # 入口
│       ├── App.tsx                 # 路由配置
│       ├── index.css               # 全局样式 (暗色金融主题)
│       ├── store/
│       │   └── ipoStore.ts         # Zustand 状态管理
│       ├── components/
│       │   ├── Layout.tsx          # 布局 (导航栏 + Footer + 响应式)
│       │   ├── HeatTag.tsx         # 热度标签组件 (火热/热/温和/冷清)
│       │   ├── StatCard.tsx        # KPI 统计卡片
│       │   └── IPOCard.tsx         # 新股表格行组件
│       └── pages/
│           ├── Home.tsx            # 新股看板
│           ├── AnalysisPage.tsx    # 策略分析
│           ├── InsightsPage.tsx    # 市场洞察
│           └── HistoryPage.tsx     # 历史回测
│
├── backend/                        # Python FastAPI
│   ├── Dockerfile                  # Python 3.11-slim
│   ├── requirements.txt
│   ├── run.py                      # 启动脚本
│   ├── .env                        # 环境变量
│   └── app/
│       ├── __init__.py
│       ├── main.py                 # FastAPI 入口 + CORS + 路由挂载
│       ├── config.py               # pydantic-settings 配置
│       ├── database.py             # SQLAlchemy ORM 配置
│       ├── models/
│       │   ├── __init__.py
│       │   ├── ipo.py              # IPO 数据模型
│       │   ├── analysis.py         # 分析记录模型
│       │   └── history.py          # 历史表现 + 策略准确率模型
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── ipo.py              # Pydantic 响应/请求 Schema
│       │   ├── analysis.py
│       │   └── history.py
│       ├── routers/
│       │   ├── __init__.py         # 统一导出路由
│       │   ├── ipos.py             # IPO CRUD + Mock 端点
│       │   ├── analysis.py         # 分析端点
│       │   ├── insights.py         # 市场洞察端点
│       │   └── history.py          # 历史回测端点
│       └── services/
│           ├── __init__.py
│           ├── analysis_engine.py  # 核心分析引擎
│           └── data_fetcher.py     # Mock 数据 + 爬虫框架
│
└── docker/
    └── nginx/
        └── default.conf            # Nginx 生产配置
```

---

## 3. 前端架构

### 3.1 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 18.x | UI 框架 |
| TypeScript | 5.8 | 类型安全 |
| Vite | 6.4 | 构建工具 + 开发服务器 |
| Tailwind CSS | 3.x | 原子化样式 |
| React Router | 7.x | 客户端路由 |
| Zustand | 5.x | 轻量级状态管理 |
| Chart.js | 4.x | 数据可视化 |
| Lucide React | - | 图标库 |

### 3.2 页面路由

| 路径 | 页面 | 组件 | 核心功能 |
|------|------|------|---------|
| `/` | 新股看板 | `Home.tsx` | 新股列表表格、KPI 统计栏、热度指南 |
| `/analysis/:id` | 策略分析 | `AnalysisPage.tsx` | 四维分析卡片、成本计算器 |
| `/insights` | 市场洞察 | `InsightsPage.tsx` | 板块联动、情绪词典、资金规划 |
| `/history` | 历史回测 | `HistoryPage.tsx` | 历史表现表、策略准确率 |

### 3.3 组件树

```
App (BrowserRouter)
  └── Layout (导航栏 + Footer)
        ├── Home
        │     ├── StatCard × 4        (KPI: 正在招股/即将上市/平均超购/总募资)
        │     ├── ipo-table
        │     │     └── IPOCard × N   (新股表格行 + HeatTag)
        │     └── 热度指引卡片 × 3
        │
        ├── AnalysisPage
        │     ├── IPO Header Card     (名称/代码/招股价/评级标签)
        │     ├── SectionCard × 4     (回拨/评级/成本/风险 折叠卡片)
        │     └── Cost Calculator     (打和点对比)
        │
        ├── InsightsPage
        │     ├── 板块联动面板          (gradient-border 卡片)
        │     ├── 情绪词典列表          (编号卡片)
        │     └── 资金规划进度条        (分配比例可视化)
        │
        └── HistoryPage
              ├── StatCard × 3        (已分析新股/平均涨幅/准确率)
              └── 历史表现表格
```

### 3.4 状态管理

使用 Zustand 管理全局数据：

```typescript
// store/ipoStore.ts
interface IPOStore {
  ipos: IPOItem[];           // 新股列表
  loading: boolean;          // 加载状态
  error: string | null;      // 错误信息
  fetchIPOs: () => Promise<void>;   // 获取全部新股
  fetchActiveIPOs: () => Promise<void>;  // 获取招股中的新股
}
```

### 3.5 样式主题

采用暗色金融主题，CSS 变量统一管理：

```css
--bg-primary: #0a1628;       /* 深蓝色主背景 */
--bg-card: #1a2d47;          /* 卡片背景 */
--bg-card-hover: #1f3553;    /* 卡片悬停 */
--accent-gold: #d4a843;      /* 金色强调色 */
--accent-green: #2ecc71;     /* 上涨/安全 */
--accent-red: #e74c3c;       /* 下跌/风险 */
```

### 3.6 开发代理配置

Vite 开发服务器通过 proxy 将 `/api/*` 请求转发到后端，避免跨域问题：

```typescript
// vite.config.ts
server: {
  port: 5174,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true,
    },
  },
}
```

---

## 4. 后端架构

### 4.1 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.11+ | 运行环境 |
| FastAPI | 0.110+ | 异步 Web 框架 |
| Uvicorn | 0.29+ | ASGI 服务器 |
| SQLAlchemy | 2.x | ORM 框架 |
| Pydantic | 2.x | 数据校验 |
| httpx | 0.27+ | HTTP 客户端 (数据抓取) |

### 4.2 应用入口

```python
# app/main.py
- FastAPI 应用初始化 (title, description, version)
- CORS 中间件配置
- 生命周期管理 (lifespan): 启动时自动创建数据库表
- 4 个路由模块挂载到 /api/v1 前缀
- 根路径 / 返回服务状态
- /health 健康检查端点
```

### 4.3 配置管理

使用 `pydantic-settings` 从环境变量和 `.env` 文件加载配置：

```python
# app/config.py
class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./hkipo.db"   # 开发: SQLite
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:5174"]
```

### 4.4 路由模块

| 路由 | 前缀 | 端点 | 功能 |
|------|------|------|------|
| `routers/ipos.py` | `/api/v1/ipos` | `/mock`, `/{id}`, `/stats` | IPO 列表、详情、统计 |
| `routers/analysis.py` | `/api/v1/analysis` | `/{ipo_id}` | 个股策略分析 |
| `routers/insights.py` | `/api/v1/insights` | `/glossary`, `/sector`, `/market` | 市场洞察 |
| `routers/history.py` | `/api/v1/history` | `/`, `/accuracy` | 历史表现、准确率 |

### 4.5 服务层

| 服务 | 文件 | 职责 |
|------|------|------|
| `AnalysisEngine` | `analysis_engine.py` | 回拨推演、策略评级、成本测算、风险评估 |
| `DataFetcher` | `data_fetcher.py` | Mock 数据提供、数据抓取框架 |

### 4.6 Mock 数据策略

开发阶段使用内置 Mock 数据，包含 8 只港股新股真实背景数据：

```
海光芯正 (01191)  - 超购1296x, 半导体, 即将上市
来福谐波 (03952)  - 超购2766x, 机器人, 即将上市
真健康医疗 (02697)- 超购682x,  手术机器人, 即将上市
鲟龙科技 (06715)  - 超购12.5x, 消费食品, 即将上市
江西生物 (06915)  - 超购219x,  生物医药, 即将上市
安克创新 (00668)  - 超购35.6x, 消费电子, 已定价
同仁堂医养 (02667)- 超购1.4x,  中医养老, 招股中
圣邦股份 (03661)  - 超购251x,  半导体,   已上市
```

---

## 5. 数据模型

### 5.1 ER 图

```
┌─────────────────┐       ┌──────────────────────┐
│      IPO        │ 1──1  │    IPOAnalysis        │
│─────────────────│       │──────────────────────│
│ id (PK)         │       │ id (PK)               │
│ name / code     │       │ ipo_id (FK)           │
│ price range     │       │ strategy_rating       │
│ entry_fee       │       │ rating_reason         │
│ subscription    │       │ cost_breakdown (JSON) │
│   dates         │       │ risk_warnings         │
│ sponsor         │       └──────────────────────┘
│ cornerstone     │
│ margin_ratio    │ 1──N  ┌──────────────────────┐
│ heat_tag        │       │ HistoricalPerformance │
│ status          │       │──────────────────────│
│ sector          │       │ id (PK)               │
│ created_at      │       │ ipo_id (FK)           │
│ updated_at      │       │ dark_pool_change      │
└─────────────────┘       │ first_day_change      │
                          │ lottery_rate          │
                          └──────────────────────┘
```

### 5.2 IPO 数据模型字段说明

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `name` | VARCHAR(200) | 新股名称 | "同仁堂医养" |
| `code` | VARCHAR(20) | 股票代码(唯一) | "02667.HK" |
| `price_low` | DECIMAL(10,2) | 招股价下限 | 5.48 |
| `price_high` | DECIMAL(10,2) | 招股价上限 | 6.21 |
| `shares_per_lot` | INTEGER | 每手股数 | 500 |
| `entry_fee` | DECIMAL(12,2) | 入场费(港元) | 3136.31 |
| `subscription_start/end` | DATE | 招股起止日期 | "2026-06-27"/"2026-07-03" |
| `listing_date` | DATE | 上市日期 | "2026-07-08" |
| `sponsor` | VARCHAR(500) | 保荐人 | "中金公司" |
| `margin_ratio` | DECIMAL(10,2) | 孖展超购倍数 | 1.40 |
| `heat_tag` | VARCHAR(10) | 热度标签 | "冷清" |
| `status` | VARCHAR(20) | 状态枚举 | subscribing/priced/listing/listed |

### 5.3 状态机流转

```
subscribing (招股中)
     │ 招股结束
     ▼
priced (已定价)
     │ 暗盘
     ▼
listing (即将上市)
     │ 首日上市
     ▼
listed (已上市)
```

---

## 6. API 接口规范

### 6.1 通用规范

- **基础路径**: `/api/v1`
- **请求方法**: GET / POST
- **内容类型**: `application/json`
- **时间格式**: ISO 8601 (`YYYY-MM-DD HH:mm:ss`)
- **日期格式**: `YYYY-MM-DD`
- **错误响应**: `{"detail": "错误描述"}`

### 6.2 接口清单

| 方法 | 路径 | 描述 | 返回示例 |
|------|------|------|---------|
| GET | `/api/v1/ipos/mock` | 获取 Mock 新股列表 | `[IPOItem]` |
| GET | `/api/v1/ipos/{id}` | 获取单个新股详情 | `IPOItem` |
| GET | `/api/v1/analysis/{ipo_id}` | 获取策略分析 | `IPOAnalysis` |
| GET | `/api/v1/insights/glossary` | 情绪词典 | `{glossary: [...]}` |
| GET | `/api/v1/insights/sector` | 板块联动 | `{sector_linking: [...]}` |
| GET | `/api/v1/insights/market` | 资金规划 | `{fund_allocation: [...]}` |
| GET | `/api/v1/history` | 历史表现列表 | `[HistoryItem]` |
| GET | `/api/v1/history/accuracy` | 策略准确率 | `{total, correct, accuracy_rate}` |
| GET | `/` | 服务状态 | `{status, message}` |
| GET | `/health` | 健康检查 | `{status, version}` |

### 6.3 核心数据结构

```typescript
// IPO 列表项
interface IPOItem {
  id: number;
  name: string;            // 新股名称
  code: string;            // 股票代码
  price_low: number;       // 招股价下限
  price_high: number;      // 招股价上限
  shares_per_lot: number;  // 每手股数
  entry_fee: number;       // 入场费
  subscription_start: string;
  subscription_end: string;
  listing_date: string;
  sponsor: string;         // 保荐人
  cornerstone: string;     // 基石投资者
  margin_ratio: number;    // 孖展超购倍数
  cash_ratio: number;      // 现金超购倍数
  sector: string;          // 所属板块
  heat_tag: '火热' | '热' | '温和' | '冷清';
  strategy_rating: string; // 策略评级
  status: string;          // 状态
}

// 策略分析
interface IPOAnalysis {
  clawback: {
    current_ratio: number;         // 当前超购倍数
    clawback_threshold: string;    // 触发档位描述
    clawback_percentage: number;   // 回拨比例
    retail_shares: number;         // 甲组分派手数
    estimated_lottery_rate: string;// 预估中签率
  };
  rating: {
    level: string;          // 评级文字 (如 "谨慎参与/白嫖")
    reason: string[];       // 核心理由列表
  };
  cost: {
    cash: { total_cost: number; break_even: number };
    margin_10x: { total_cost: number; break_even: number };
    margin_20x: { total_cost: number; break_even: number };
  };
  risk: {
    sponsor_break_rate: string;  // 保荐人破发率
    sector_risk: string[];       // 行业风险
    market_risk: string[];       // 市场风险
  };
}
```

---

## 7. 核心分析引擎

### 7.1 回拨机制推演

基于港交所回拨规则：

| 超购倍数 | 公开发售比例 | 描述 |
|----------|------------|------|
| < 15x | 10% | 无回拨 |
| 15x - 50x | 30% | 中等回拨 |
| 50x - 100x | 40% | 大规模回拨 |
| ≥ 100x | 50% | 超大规模回拨 |

### 7.2 策略评级

综合评分体系（满分 100）：

| 维度 | 权重 | 评分依据 |
|------|------|---------|
| 孖展倍数 | 40% | ≥100x:+35分 / ≥50x:+25分 / ≥15x:+15分 / <5x:-5分 |
| 板块热度 | 30% | 生物医药:90分 / 科技:80分 / 消费:75分 / 能源:60分 |
| 入场费 | 15% | ≤5000:+10分 / ≤10000:+5分 / >20000:-5分 |
| 数据完整性 | 5% | 数据齐全:+5分 |

评级映射：

| 分数 | 评级 | 操作建议 |
|------|------|---------|
| 85-100 | A | 全力融资申购 |
| 70-84 | B | 现金一手铺开 |
| 50-69 | C | 谨慎参与/白嫖 |
| 0-49 | D | 放弃申购 |

### 7.3 成本测算模型

```
孖展利息 = (入场费 × 孖展倍数 - 入场费) × 年利率 / 365 × 计息天数
总成本   = 孖展利息 + 申购手续费 (HK$100)
打和点   = 总成本 / 入场费 × 100%
```

默认参数：孖展利率 3.88%，计息 7 天

### 7.4 风险评估

三维度评估：保荐人声誉（30%）+ 板块风险（30%）+ 孖展热度（40%）

- **低风险**（score ≤ 40）：建议积极申购
- **中风险**（score 41-60）：结合资金情况决定
- **高风险**（score > 60）：建议谨慎回避

---

## 8. 部署架构

### 8.1 开发环境

```
┌──────────────┐     Proxy (/api/*)    ┌──────────────┐
│  Vite Dev    │ ────────────────────→ │  FastAPI Dev │
│  localhost:5174│                     │  localhost:8000│
└──────────────┘                       └──────┬───────┘
                                              │
                                       ┌──────▼───────┐
                                       │  SQLite DB    │
                                       │  hkipo.db     │
                                       └──────────────┘
```

### 8.2 生产环境 (Docker Compose)

```
                                   VPS 服务器
┌──────────────────────────────────────────────────────────┐
│  ┌─────────────────────────────────────────────────┐     │
│  │                  Docker 网络                      │     │
│  │                                                   │     │
│  │  ┌──────────────┐    ┌──────────────┐            │     │
│  │  │  Nginx (80)   │    │  FastAPI     │            │     │
│  │  │  React 静态   │←──→│  (8000)      │            │     │
│  │  │  SPA 文件     │    │  分析引擎     │            │     │
│  │  └──────────────┘    └──────┬───────┘            │     │
│  │                              │                     │     │
│  │                     ┌───────▼───────┐             │     │
│  │                     │  PostgreSQL   │             │     │
│  │                     │  (5432)       │             │     │
│  │                     └───────────────┘             │     │
│  └─────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────┘
```

### 8.3 Docker Compose 服务定义

```yaml
version: '3.8'
services:
  frontend:       # React SPA → Nginx
    build: ./frontend
    ports: ["80:80"]
    depends_on: [backend]

  backend:        # FastAPI
    build: ./backend
    ports: ["8000:8000"]
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/hkipo
    depends_on:
      - postgres

  postgres:       # 数据库
    image: postgres:16-alpine
    volumes: [postgres_data:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
```

### 8.4 Nginx 配置要点

```
- 前端 SPA: 根路径返回 index.html，支持前端路由 fallback
- API 代理: /api/* → backend:8000
- 静态缓存: /assets/* → 1年有效期
- Gzip 压缩: text/css, application/json, application/javascript
- CORS 头: 跨域支持
```

### 8.5 环境要求

| 资源 | 开发环境 | 生产环境 (VPS) |
|------|---------|---------------|
| Node.js | 20+ | - (Docker) |
| Python | 3.11+ | - (Docker) |
| Docker | - | 24+ |
| Docker Compose | - | 2.x |
| 内存 | 4GB | 2GB+ |
| 磁盘 | - | 10GB+ |

---

## 9. 开发工作流

### 9.1 本地启动

```bash
# 1. 启动后端
cd backend
pip install -r requirements.txt
python run.py          # http://localhost:8000

# 2. 启动前端 (新终端)
cd frontend
npm install
npm run dev            # http://localhost:5174
```

### 9.2 构建检查

```bash
cd frontend
npm run build          # TypeScript 编译 + Vite 构建
npm run check          # 仅类型检查
npm run lint           # ESLint 检查
```

### 9.3 部署到 VPS

```bash
# 1. 上传项目到 VPS
scp -r ./HK_NewsStock user@vps:/app/

# 2. 启动全部服务
cd /app/HK_NewsStock
docker-compose up -d --build

# 3. 查看日志
docker-compose logs -f

# 4. 停止
docker-compose down
```

### 9.4 数据准备

当前使用 Mock 数据模式，无需连接数据库即可运行。生产环境接入真实数据后：

1. 配置 PostgreSQL 连接（修改 `.env` 的 `DATABASE_URL`）
2. 启动后自动通过 `Base.metadata.create_all()` 建表
3. 接入爬虫定时抓取替代 Mock 数据

---

## 10. 运维指南

### 10.1 健康检查

```
GET /health
→ {"status": "healthy", "version": "1.0.0"}
```

### 10.2 常见问题

| 问题 | 排查方向 |
|------|---------|
| API 返回 500 | 检查后端日志 (`docker-compose logs backend`) |
| 页面数据显示为空 | 确认后端已启动，检查 `/api/v1/ipos/mock` 是否返回正常 |
| 跨域错误 | 开发环境使用 Vite proxy (端口 5174→8000)，生产环境配置 Nginx |
| 数据库连接失败 | 检查 `DATABASE_URL` 配置，确保 PostgreSQL 已启动 |

### 10.3 性能优化方向

- **缓存**: 引入 Redis 缓存热门数据（IPO 列表缓存 5 分钟）
- **数据抓取**: 使用 APScheduler 实现定时任务，控制抓取间隔 ≥3 秒
- **前端**: 图片懒加载、代码分割、CDN 加速静态资源
- **后端**: 数据库连接池优化、API 响应压缩

---

> 以上分析基于公开数据与模型推演，不构成投资建议。港股打新存在破发风险，请理性决策。