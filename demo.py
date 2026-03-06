# -*- coding: utf-8 -*-
"""
A 股模拟交易器 - 演示脚本（1 万元版）
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trader import create_trader

print("=" * 60)
print("A 股模拟交易器 - 福贵版")
print("=" * 60)

# 1. 初始化
print("\n[1] 初始化账户")
trader = create_trader(10000)
print("    初始资金：10,000 元")

# 2. 查看初始状态
print("\n[2] 初始资产总览")
summary = trader.get_portfolio_summary()
print("    总资产：{:,.2f} 元".format(summary['total_assets']))

# 3. 查询股票价格
print("\n[3] 查询股票价格")
stocks = ["600519", "300750", "000858", "601318"]
for code in stocks:
    info = trader.get_stock_info(code)
    if info and "error" not in info:
        name = info.get('name', 'N/A')
        price = info.get('price', 0)
        print("    {}: {} - {:.2f} 元".format(code, name, price))

# 4. 买入低价股（1 万能买的）
print("\n[4] 买入操作 - 中国平安 601318")
# 中国平安约 62 元，买 100 股（1 手）约 6200 元
info = trader.get_stock_info("601318")
price = info.get('price', 62) if info else 62
print("    买入：601318 x 100 股 @ {:.2f} 元".format(price))
result = trader.buy("601318", price=price, quantity=100, comment="保险龙头")
if result.get("success"):
    print("    成交！总成本：{:,.2f} 元".format(result['total_cost']))
    print("    剩余资金：{:,.2f} 元".format(result['cash_remaining']))
else:
    print("    失败：{}".format(result.get('error')))

# 5. 查看持仓
print("\n[5] 当前持仓")
positions = trader.get_positions()
if positions:
    print("    {:<8} {:>6} {:>10} {:>12}".format('代码', '数量', '成本价', '市值'))
    print("    " + "-" * 40)
    for pos in positions:
        print("    {:<8} {:>6} {:>9.2f} {:>11.2f}".format(
            pos['symbol'], pos['quantity'], pos['avg_price'], pos['market_value']))

# 6. 资产总览
print("\n[6] 资产总览")
summary = trader.get_portfolio_summary()
print("    初始资金：   {:>12,.2f} 元".format(summary['initial_capital']))
print("    可用现金：   {:>12,.2f} 元".format(summary['cash']))
print("    持仓市值：   {:>12,.2f} 元".format(summary['market_value']))
print("    " + "-" * 30)
print("    总资产：     {:>12,.2f} 元".format(summary['total_assets']))
print("    总盈亏：     {:>12,.2f} 元 ({:>+,.2f}%)".format(summary['total_return'], summary['total_return_pct']))

# 7. 交易记录
print("\n[7] 交易记录")
trades = trader.get_trade_history()
for t in trades:
    type_str = "买入" if t.get('type') == 'buy' else "卖出"
    print("    {} {} x {} 股 @ {:.2f} 元".format(
        type_str, t.get('symbol'), t.get('quantity'), t.get('price')))

print("\n" + "=" * 60)
print("演示完成！")
print("=" * 60)
