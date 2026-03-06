# A 股量化交易策略系统

## 系统架构

```
┌────────────────────────────────────────────────────────────┐
│                    策略配置层                               │
│  config_strategy.py                                        │
│  - 价值投资参数 (PE, PB, ROE, 股息率)                       │
│  - 技术参数 (MA, MACD, RSI, 布林带)                         │
│  - 风险参数 (止损，止盈，仓位)                              │
│  - 预设：保守/平衡/激进                                     │
└────────────────────────────────────────────────────────────┘
                            │
         ┌──────────────────┼──────────────────┐
         ▼                  ▼                  ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   价值投资引擎   │ │   量化分析引擎   │ │   回测优化引擎   │
│                 │ │                 │ │                 │
│ - PE/PB 估值     │ │ - 均线系统      │ │ - 历史回测      │
│ - ROE 分析       │ │ - MACD 指标      │ │ - 参数优化      │
│ - 财务健康      │ │ - RSI 超买超卖   │ │ - 夏普比率      │
│ - 成长性的      │ │ - 布林带        │ │ - 最大回撤      │
│ - 股息率        │ │ - 成交量分析    │ │ - 胜率统计      │
└─────────────────┘ └─────────────────┘ └─────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────┐
│                    交易执行层                               │
│  strategy.py                                               │
│  - 信号生成 (置信度阈值)                                    │
│  - 仓位管理 (动态调整)                                      │
│  - 止盈止损 (移动止损)                                      │
│  - 交易日志                                                 │
└────────────────────────────────────────────────────────────┘
```

## 核心策略

### 1. 价值投资评分 (0-100)

| 指标 | 权重 | 评分标准 |
|------|------|----------|
| PE 市盈率 | 25% | <12.5(25 分), <25(15-25 分), >25(0-10 分) |
| ROE 净资产收益率 | 25% | >15%(25 分), >8%(15-25 分), <8%(0-15 分) |
| 营收/利润增长 | 20% | 双增长 (20 分), 单增长 (10 分) |
| 股息率 | 15% | >2%(15 分), >1%(10 分) |
| 资产负债率 | 15% | <42%(10 分), <60%(5 分), >60%(0 分) |

**信号：**
- ≥70 分：强烈推荐买入
- 50-70 分：持有
- ≤30 分：卖出

### 2. 技术面评分 (0-100)

| 指标 | 权重 | 评分标准 |
|------|------|----------|
| 均线系统 | 25% | 多头排列 (25 分), 价格在 MA20 上 (15 分) |
| MACD | 25% | 金叉 + 红柱 (25 分), 零轴上 (10 分) |
| RSI | 20% | <30 超卖 (25 分), 30-40(15 分), >70 超买 (0 分) |
| 布林带 | 15% | 突破下轨 (20 分), 下半区 (10 分), 突破上轨 (0 分) |
| 成交量 | 15% | 放量 2 倍 (15 分), 温和放量 (10 分) |

**信号：**
- ≥70 分：技术面强势，买入
- 50-70 分：中性，持有
- ≤30 分：技术面弱势，卖出

### 3. 综合信号

```
综合评分 = 价值评分 × 40% + 技术评分 × 40% + 情绪评分 × 20%

信号生成:
- 综合≥70 且 置信度≥0.65 → 买入
- 综合≤30 且 置信度≥0.60 → 卖出
- 其他 → 持有
```

## 风险管理

### 仓位控制
```python
max_position_pct = 0.40      # 单只股票最大 40%
min_position_pct = 0.10      # 单只股票最小 10%
max_total_position = 5       # 最多持 5 只股票
```

### 止盈止损
```python
stop_loss_pct = -0.08        # 止损 -8%
take_profit_pct = 0.15       # 止盈 +15%
trailing_stop_pct = 0.05     # 移动止损 5%

# 动态止损 (基于 ATR 波动率)
volatility_stop_loss = True
atr_multiplier = 2.5         # ATR × 2.5 为止损距离
```

### 资金管理
```python
max_daily_trade = 3          # 每日最多 3 笔交易
max_drawdown_pct = -0.15     # 最大回撤 -15% (触发清仓)
```

## 策略配置

### 三种预设

| 配置 | 止损 | 止盈 | 最大仓位 | 适合人群 |
|------|------|------|----------|----------|
| 保守型 | -5% | +10% | 25% | 风险厌恶 |
| 平衡型 | -8% | +15% | 35% | 稳健投资 |
| 激进型 | -12% | +25% | 50% | 风险承受强 |

### 自定义配置

```python
from config_strategy import StrategyConfig, load_config

# 加载平衡型配置
config = load_config("balanced")

# 自定义参数
config.risk_params.stop_loss_pct = -0.10
config.risk_params.take_profit_pct = 0.20
config.technical_params.rsi_oversold = 25  # 更严格的超卖线

# 保存配置
from config_strategy import save_config
save_config(config, "my_strategy.json")
```

## 回测与优化

### 运行回测
```bash
cd a-sim-trader
python backtest.py
```

### 回测指标

| 指标 | 说明 | 优秀标准 |
|------|------|----------|
| 总收益 | 回测期间总回报 | >20% |
| 年化收益 | 年化回报率 | >30% |
| 最大回撤 | 最大亏损幅度 | <-15% |
| 夏普比率 | 风险调整后收益 | >1.0 |
| 胜率 | 盈利交易占比 | >50% |

### 参数优化

```python
from backtest import BacktestEngine

engine = BacktestEngine()
result = engine.optimize_params(
    symbols=["002230", "600009", "600028"],
    days=30
)

# 输出最优参数组合
print(f"最优配置：{result['best']['name']}")
print(f"夏普比率：{result['best']['sharpe']}")
```

## 使用示例

### 1. 分析单只股票

```python
from quant_analyzer import QuantAnalyzer
from config_strategy import load_config

config = load_config("balanced")
analyzer = QuantAnalyzer(config)

result = analyzer.analyze_stock("002230")

print(f"价值评分：{result.value_score}")
print(f"技术评分：{result.technical_score}")
print(f"信号：{result.signal}")
print(f"目标价：{result.target_price}")
print(f"止损价：{result.stop_price}")
```

### 2. 执行交易

```python
from strategy import TradingStrategy

strategy = TradingStrategy()
result = strategy.run_session("morning")

# 查看交易结果
for r in result['results']:
    print(f"{r['symbol']}: {r['execution']}")
```

### 3. 查看日志

```bash
# 今日日志
type logs\2026-03-06.md

# 日报
python journal.py
```

## 策略迭代

### 每周复盘

1. 查看本周交易记录
2. 分析盈亏原因
3. 调整策略参数
4. 运行回测验证

### 学习机制

```python
# 从历史交易中学习
from journal import TradingJournal

journal = TradingJournal()
weekly = journal.get_weekly_summary()

print(f"本周交易：{weekly['trade_count']}笔")
print(f"胜率：{weekly['buy_count'] / weekly['trade_count'] * 100:.1f}%")
print(f"总盈亏：{weekly['total_profit']:.2f}元")
```

## 文件结构

```
a-sim-trader/
├── config_strategy.py    # 策略配置 ⭐
├── quant_analyzer.py     # 量化分析引擎 ⭐
├── backtest.py           # 回测引擎 ⭐
├── strategy.py           # 交易执行
├── journal.py            # 日志与复盘
├── trader.py             # 核心交易
├── data_source.py        # 数据源
├── logs/                 # 交易日志
│   ├── 2026-03-06.md
│   └── ...
└── STRATEGY.md           # 本文档
```

## 下一步优化

1. **数据源增强**
   - 接入真实财务数据 API
   - 添加板块/行业分析
   - 北向资金流向

2. **策略扩展**
   - 添加动量策略
   - 添加均值回归策略
   - 机器学习预测

3. **风险控制**
   - 黑天鹅事件检测
   - 相关性分析
   - 压力测试

---

*策略系统持续迭代中...*
