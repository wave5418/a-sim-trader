# -*- coding: utf-8 -*-
"""
建仓脚本 - 根据 Top 20 筛选结果建仓
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from multi_account import MultiAccountManager
from quant_analyzer import QuantAnalyzer
from config_strategy import load_config

def build_positions():
    """执行建仓"""
    manager = MultiAccountManager()
    config = load_config("balanced")
    analyzer = QuantAnalyzer(config)
    
    print("="*80)
    print("开始建仓操作")
    print("="*80)
    
    # Top 20 股票（根据之前筛选结果）
    top_stocks = [
        ("300088", "长信科技", 6.74),
        ("601975", "招商南油", 4.54),
        ("300020", "银江技术", 4.68),
        ("300070", "碧水源", 4.08),
        ("300034", "钢研高纳", 21.61),
        ("300118", "东方日升", 18.82),
        ("601318", "中国平安", 62.17),
        ("600009", "上海机场", 29.45),
        ("300124", "汇川技术", 70.39),
        ("300059", "东方财富", 21.09),
    ]
    
    # 获取实时价格
    print("\n获取实时价格...")
    stock_prices = []
    for code, name, _ in top_stocks:
        result = analyzer.analyze_stock(code)
        if result and result.price > 0:
            stock_prices.append((code, name, result.price, result.total_score))
            print(f"  {code} {name}: {result.price:.2f}元 (评分:{result.total_score:.1f})")
    
    # 按评分排序
    stock_prices.sort(key=lambda x: x[3], reverse=True)
    
    print("\n" + "-"*80)
    
    # 仓位 1: 已有持仓，只调仓（现金 1000 元，可买低价股）
    print("\n【仓位 1】预设持股 - 调仓")
    trader1 = manager.get_account("portfolio_1")
    if trader1:
        summary = trader1.get_portfolio_summary()
        print(f"  可用现金：{summary['cash']:.0f}元")
        
        # 现金少，只能买低价股
        for code, name, price, score in stock_prices[:3]:
            if price < 10 and summary['cash'] > price * 100 * 1.01:
                quantity = 100  # 买 1 手
                cost = price * quantity * 1.001
                if cost <= summary['cash']:
                    result = trader1.buy(code, price, quantity, comment="建仓-Top20")
                    if result.get('success'):
                        print(f"  [OK] 买入 {code} {name} x{quantity} @ {price:.2f}元 = {result['total_cost']:.2f}元")
                    summary = trader1.get_portfolio_summary()
    
    manager._save_account("portfolio_1")
    
    # 仓位 2:20 万，分散建仓（每只约 2 万，10 只股票）
    print("\n【仓位 2】20 万资金 - 分散建仓")
    trader2 = manager.get_account("portfolio_2")
    if trader2:
        per_stock = 20000  # 每只 2 万
        
        for code, name, price, score in stock_prices[:8]:  # 买 8 只
            quantity = int(per_stock / price / 100) * 100
            if quantity >= 100:
                result = trader2.buy(code, price, quantity, comment="建仓-Top20")
                if result.get('success'):
                    print(f"  [OK] 买入 {code} {name} x{quantity} @ {price:.2f}元 = {result['total_cost']:.2f}元")
    
    manager._save_account("portfolio_2")
    
    # 仓位 3:200 万，集中建仓（每只约 20 万，10 只股票）
    print("\n【仓位 3】200 万资金 - 集中建仓")
    trader3 = manager.get_account("portfolio_3")
    if trader3:
        per_stock = 200000  # 每只 20 万
        
        for code, name, price, score in stock_prices[:10]:  # 买 10 只
            quantity = int(per_stock / price / 100) * 100
            if quantity >= 100:
                result = trader3.buy(code, price, quantity, comment="建仓-Top20")
                if result.get('success'):
                    print(f"  [OK] 买入 {code} {name} x{quantity} @ {price:.2f}元 = {result['total_cost']:.2f}元")
    
    manager._save_account("portfolio_3")
    
    # 显示结果
    print("\n" + "="*80)
    print("建仓完成 - 账户总览")
    print("="*80)
    
    for acc_id in ["portfolio_1", "portfolio_2", "portfolio_3"]:
        summary = manager.get_account_summary(acc_id)
        print(f"\n【{summary['name']}】")
        print(f"  初始资金：{summary['initial_capital']:>12,.0f} 元")
        print(f"  可用现金：{summary['cash']:>12,.0f} 元")
        print(f"  持仓市值：{summary['market_value']:>12,.0f} 元")
        print(f"  总资产：  {summary['total_assets']:>12,.0f} 元")
        print(f"  总盈亏：  {summary['total_return']:>12,.0f} 元 ({summary['total_return_pct']:+.2f}%)")
        print(f"  持仓数量：{summary['position_count']} 只")
        
        if summary['positions']:
            print("  持仓明细:")
            for pos in summary['positions']:
                print(f"    {pos['symbol']}: {pos['quantity']}股 @ {pos['avg_price']:.2f}元")
    
    print("\n" + "="*80)


if __name__ == "__main__":
    build_positions()
