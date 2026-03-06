# A 股模拟交易器 - 快速上手

## 一、安装

```bash
cd a-sim-trader
pip install -r requirements.txt
```

## 二、使用方法

### 方法 1：命令行交互

```bash
python cli.py
```

### 方法 2：Python 代码

```python
from trader import create_trader

# 初始化（默认 1 万元）
trader = create_trader(10000)

# 查股价
info = trader.get_stock_info("601318")
print(info)

# 买入 100 股
trader.buy("601318", price=62, quantity=100)

# 卖出
trader.sell("601318", price=65, quantity=100)

# 看持仓
print(trader.get_positions())

# 看总资产
print(trader.get_portfolio_summary())
```

### 方法 3：交易提醒（每日三次）

```python
from scheduler import get_reminder

reminder = get_reminder()
if reminder:
    print(reminder['message'])
```

## 三、交易时段

| 时段 | 时间 | 说明 |
|------|------|------|
| 早盘 | 09:25-09:35 | 集合竞价后 |
| 午盘 | 13:00-13:10 | 午后开盘 |
| 收盘 | 14:50-15:00 | 收盘前 |

**每时段限交易 1 次**，避免频繁操作。

## 四、配置

- 初始资金：10,000 元
- 数据源：腾讯财经（稳定免费）
- 交易规则：T+1、印花税 0.05%、佣金 0.025%（最低 5 元）

## 五、文件说明

| 文件 | 说明 |
|------|------|
| `trader.py` | 核心交易逻辑 |
| `data_source.py` | 腾讯数据源 |
| `scheduler.py` | 定时提醒 |
| `cli.py` | 命令行界面 |
| `demo.py` | 演示脚本 |
