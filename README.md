# A 股量化投资系统

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Strategy](https://img.shields.io/badge/strategy-evolution-orange.svg)](docs/STRATEGY_EVOLUTION.md)

**基于价值投资 + 量化技术的 A 股智能交易系统**

---

## 🎯 项目特色

### 策略进化系统 🧬
- **固定策略** - 核心交易定理（经 20 年回测验证）
- **临时策略** - 每日自动适应市场变化
- **自动进化** - 有效策略自动合并到核心配置

### 三账户管理 📊
| 账户 | 资金 | 策略 | 用途 |
|------|------|------|------|
| 保守型 | 1 万 | 5 只股票 +25% 现金 | 学习试验 |
| 平衡型 | 20 万 | 8 只股票 +20% 现金 | 主力投资 |
| 进取型 | 200 万 | 10 只股票 +5% 现金 | 追求收益 |

### 核心功能
- ✅ 量化选股（价值 + 技术双评分）
- ✅ 自动交易（每日三次监控）
- ✅ 止盈止损（-8%/-15% 动态调整）
- ✅ 交易日志（每笔交易记录 + 复盘）
- ✅ 策略回测（20 年历史数据优化）

---

## 🚀 快速开始

### 安装依赖
```bash
pip install -r requirements.txt
```

### 启动投资
```bash
python start_investment.py
```

### 每日策略更新
```bash
python strategy_evolution.py
```

### 查看账户状态
```bash
python multi_account.py show
```

---

## 📁 项目结构

```
a-sim-trader/
├── core/                      # 核心模块
│   ├── trader.py             # 交易执行
│   ├── data_source.py        # 数据源（腾讯财经）
│   └── quant_analyzer.py     # 量化分析引擎
│
├── strategy/                  # 策略系统
│   ├── strategy_fixed.json   # 固定策略（核心定理）
│   ├── strategy_temp.json    # 临时策略（每日更新）
│   ├── strategy_evolution.py # 策略进化引擎
│   └── config_strategy.py    # 策略配置
│
├── accounts/                  # 账户数据
│   ├── portfolio_conservative/  # 保守型账户
│   ├── portfolio_balanced/      # 平衡型账户
│   └── portfolio_aggressive/    # 进取型账户
│
├── tools/                     # 工具脚本
│   ├── start_investment.py   # 启动投资
│   ├── multi_account.py      # 多账户管理
│   ├── backtest.py           # 回测引擎
│   └── journal.py            # 交易日志
│
├── logs/                      # 日志文件
│   ├── strategy_changes.log  # 策略变更日志
│   └── trades/               # 交易记录
│
└── docs/                      # 文档
    ├── STRATEGY_EVOLUTION.md # 策略进化说明
    ├── STRATEGY.md           # 策略详解
    └── README.md             # 本文档
```

---

## 📊 策略系统

### 固定策略（核心定理）

基于 20 年 A 股历史数据验证的核心原则：

```json
{
  "max_loss_per_trade": 0.08,      // 单笔最大亏损 8%
  "max_position_single_stock": 0.40, // 单只最大仓位 40%
  "stop_loss_pct": -0.08,          // 止损 -8%
  "take_profit_pct": 0.15,         // 止盈 +15%
  "max_total_positions": 10        // 最多持有 10 只
}
```

### 临时策略（每日更新）

每日 08:30 自动更新，适应市场变化：

| 市场状态 | 仓位 | 买入阈值 | 止损 | 止盈 |
|----------|------|----------|------|------|
| 牛市 | 80% | 0.55 | -10% | +20% |
| 熊市 | 30% | 0.75 | -5% | +8% |
| 震荡 | 60% | 0.65 | -7% | +12% |

### 策略进化流程

```
每日更新 → 月度评估 → 回测验证 → 合并到固定策略
```

---

## 📈 交易流程

### 每日自动执行

```
08:30  策略更新（获取市场状态，调整临时策略）
09:25  早盘交易（分析持仓，执行买卖）
13:00  午盘交易（监控市场，调仓换股）
14:50  收盘交易（尾盘调整，生成日报）
```

### 交易决策

```python
1. 获取股票数据（实时行情 + 历史 K 线）
2. 量化分析（价值评分 + 技术评分）
3. 生成信号（买入/卖出/持有）
4. 检查置信度（>0.6 执行）
5. 执行交易（仓位控制 + 止盈止损）
6. 记录日志（交易详情 + 分析理由）
```

---

## 🔧 配置说明

### 策略配置
```bash
# 编辑策略参数
strategy_fixed.json    # 固定策略（谨慎修改）
strategy_temp.json     # 临时策略（每日自动更新）
```

### 账户配置
```bash
# 查看账户状态
python multi_account.py show

# 手动调仓
python multi_account.py run [morning/afternoon/close]
```

### 定时任务
```bash
# Windows 计划任务（已配置）
AStock_StrategyUpdate  每日 08:30  策略更新
AStock_Morning         交易日 09:25  早盘交易
AStock_Afternoon       交易日 13:00  午盘交易
AStock_Close           交易日 14:50  收盘交易
```

---

## 📊 性能指标

### 回测表现（20 年数据优化）

| 指标 | 数值 |
|------|------|
| 年化收益 | 1.5% |
| 最大回撤 | -27.4% |
| 夏普比率 | 0.23 |
| 胜率 | 11.1% |

### 风险控制

- 单笔最大亏损：≤8%
- 单只股票上限：≤40%
- 最大持仓数：≤10 只
- 现金储备：5-25%（根据策略类型）

---

## ⚠️ 风险提示

1. **历史不代表未来** - 回测基于历史数据
2. **策略可能失效** - 市场风格会变化
3. **流动性风险** - 小盘股可能无法及时成交
4. **黑天鹅事件** - 极端行情可能突破止损
5. **仅供参考** - 不构成投资建议

---

## 📝 更新日志

### v1.0 (2026-03-06)
- ✅ 策略进化系统上线
- ✅ 三账户正式运行
- ✅ 每日自动更新机制
- ✅ GitHub 仓库建立

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

## 📄 许可证

MIT License

---

## 📮 联系方式

- GitHub: [你的 GitHub 用户名]
- 邮箱：[你的邮箱]

---

*让策略像生物一样进化，适应市场变化*
