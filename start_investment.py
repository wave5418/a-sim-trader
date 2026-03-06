# -*- coding: utf-8 -*-
"""
三账户正式投资启动脚本
应用策略进化系统，重新规划仓位
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from multi_account import MultiAccountManager
from quant_analyzer import QuantAnalyzer
from config_strategy import load_config
from data_source import get_data_source
from datetime import datetime
import json


def init_three_portfolios():
    """重新初始化三个仓位"""
    print("="*80)
    print("A 股量化投资 - 三账户正式启动")
    print(f"启动时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("="*80)
    
    manager = MultiAccountManager()
    
    # 清除旧账户（如果需要）
    # 这里我们重新创建
    
    # 仓位 1: 保守型（1 万）- 学习/试验仓
    print("\n【仓位 1】保守型 - 学习试验仓")
    manager.create_account(
        account_id="portfolio_conservative",
        name="仓位 1-保守型",
        initial_capital=10000,
        positions={},
        cash=10000,
        description="保守型配置，用于学习和试验新策略"
    )
    
    # 仓位 2: 平衡型（20 万）- 主力仓
    print("\n【仓位 2】平衡型 - 主力仓")
    manager.create_account(
        account_id="portfolio_balanced",
        name="仓位 2-平衡型",
        initial_capital=200000,
        positions={},
        cash=200000,
        description="平衡型配置，主力投资账户"
    )
    
    # 仓位 3: 进取型（200 万）- 收益仓
    print("\n【仓位 3】进取型 - 收益仓")
    manager.create_account(
        account_id="portfolio_aggressive",
        name="仓位 3-进取型",
        initial_capital=2000000,
        positions={},
        cash=2000000,
        description="进取型配置，追求高收益"
    )
    
    return manager


def build_portfolio(manager: MultiAccountManager, account_id: str, 
                   strategy_type: str, top_stocks: list):
    """
    建仓
    
    Args:
        manager: 账户管理器
        account_id: 账户 ID
        strategy_type: conservative/balanced/aggressive
        top_stocks: 优选股票列表 [(code, name, price, score)]
    """
    trader = manager.get_account(account_id)
    if not trader:
        return
    
    # 根据策略类型确定参数
    if strategy_type == "conservative":
        num_stocks = 5
        position_pct = 0.15  # 每只 15%
        cash_reserve = 0.25   # 保留 25% 现金
    elif strategy_type == "balanced":
        num_stocks = 8
        position_pct = 0.10  # 每只 10%
        cash_reserve = 0.20   # 保留 20% 现金
    else:  # aggressive
        num_stocks = 10
        position_pct = 0.09  # 每只 9%
        cash_reserve = 0.05   # 保留 5% 现金
    
    summary = trader.get_portfolio_summary()
    available_cash = summary['cash'] * (1 - cash_reserve)
    
    print(f"\n【{account_id}】建仓策略：{strategy_type}")
    print(f"  可用资金：{available_cash:,.0f}元")
    print(f"  计划建仓：{num_stocks}只股票")
    print(f"  现金储备：{cash_reserve:.0%}")
    
    trades = []
    
    # 买入股票
    for i, (code, name, price, score) in enumerate(top_stocks[:num_stocks]):
        if i >= num_stocks:
            break
        
        invest_amount = available_cash / num_stocks
        quantity = int(invest_amount / price / 100) * 100
        
        if quantity >= 100:
            result = trader.buy(code, price, quantity, 
                              comment=f"建仓-{strategy_type}-{name}")
            if result.get('success'):
                trades.append({
                    'symbol': code,
                    'name': name,
                    'quantity': quantity,
                    'price': price,
                    'cost': result['total_cost']
                })
                print(f"  [OK] {code} {name} x{quantity} @ {price:.2f}元 = {result['total_cost']:,.0f}元")
    
    # 保存账户
    manager._save_account(account_id)
    
    return trades


def generate_report(manager: MultiAccountManager, trades_dict: dict):
    """生成投资报告"""
    report = []
    report.append("# A 股量化投资 - 启动报告")
    report.append(f"\n**启动时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("**策略系统**: 固定策略 + 临时策略（每日进化）")
    report.append("")
    
    report.append("## 📊 三账户总览")
    report.append("")
    report.append("| 账户 | 类型 | 初始资金 | 用途 |")
    report.append("|------|------|----------|------|")
    report.append("| 仓位 1 | 保守型 | 10,000 元 | 学习试验 |")
    report.append("| 仓位 2 | 平衡型 | 200,000 元 | 主力投资 |")
    report.append("| 仓位 3 | 进取型 | 2,000,000 元 | 追求收益 |")
    report.append("| **合计** | - | **2,210,000 元** | - |")
    report.append("")
    
    for account_id in ["portfolio_conservative", "portfolio_balanced", "portfolio_aggressive"]:
        summary = manager.get_account_summary(account_id)
        trades = trades_dict.get(account_id, [])
        
        report.append(f"## 📈 {summary['name']}")
        report.append("")
        report.append(f"**初始资金**: {summary['initial_capital']:,.0f}元")
        report.append(f"**可用现金**: {summary['cash']:,.0f}元")
        report.append(f"**持仓市值**: {summary['market_value']:,.0f}元")
        report.append(f"**总资产**: {summary['total_assets']:,.0f}元")
        report.append(f"**持仓数量**: {summary['position_count']}只")
        report.append("")
        
        if trades:
            report.append("### 建仓明细")
            report.append("")
            report.append("| 代码 | 名称 | 数量 | 价格 | 金额 | 占比 |")
            report.append("|------|------|------|------|------|------|")
            for t in trades:
                pct = t['cost'] / summary['initial_capital'] * 100
                report.append(f"| {t['symbol']} | {t['name']} | {t['quantity']} | {t['price']:.2f} | {t['cost']:,.0f} | {pct:.1f}% |")
            report.append("")
        
        report.append("---")
        report.append("")
    
    report.append("## 🔄 策略系统")
    report.append("")
    report.append("### 固定策略（核心定理）")
    report.append("- 单笔最大亏损：8%")
    report.append("- 单只最大仓位：40%")
    report.append("- 最多持有：10 只股票")
    report.append("- 止损：-8% | 止盈：+15%")
    report.append("")
    report.append("### 临时策略（每日更新）")
    report.append("- 每日 08:30 自动更新")
    report.append("- 根据市场状态调整仓位")
    report.append("- 行业轮动配置")
    report.append("- 连续 30 天验证有效后合并到固定策略")
    report.append("")
    report.append("## 📁 数据位置")
    report.append("")
    report.append("```")
    report.append("a-sim-trader/")
    report.append("├── accounts/           # 账户数据")
    report.append("├── strategy_fixed.json # 固定策略")
    report.append("├── strategy_temp.json  # 临时策略")
    report.append("├── logs/               # 交易日志")
    report.append("└── README.md           # 项目说明")
    report.append("```")
    report.append("")
    report.append("---")
    report.append("*报告由 A 股量化投资系统自动生成*")
    
    return '\n'.join(report)


def main():
    """主函数"""
    # 1. 初始化账户
    manager = init_three_portfolios()
    
    # 2. 获取优选股票（Top 20）
    print("\n" + "="*80)
    print("获取优选股票池...")
    analyzer = QuantAnalyzer()
    
    top_stocks_raw = [
        ("300088", "长信科技"),
        ("601975", "招商南油"),
        ("300020", "银江技术"),
        ("300070", "碧水源"),
        ("300034", "钢研高纳"),
        ("300118", "东方日升"),
        ("601318", "中国平安"),
        ("600009", "上海机场"),
        ("300124", "汇川技术"),
        ("300059", "东方财富"),
    ]
    
    # 获取实时价格
    top_stocks = []
    for code, name in top_stocks_raw:
        result = analyzer.analyze_stock(code)
        if result and result.price > 0:
            top_stocks.append((code, name, result.price, result.total_score))
            print(f"  {code} {name}: {result.price:.2f}元 (评分:{result.total_score:.1f})")
    
    # 按评分排序
    top_stocks.sort(key=lambda x: x[3], reverse=True)
    
    # 3. 建仓
    print("\n" + "="*80)
    print("开始建仓...")
    print("="*80)
    
    trades_dict = {}
    
    # 仓位 1: 保守型
    trades1 = build_portfolio(manager, "portfolio_conservative", "conservative", top_stocks)
    trades_dict["portfolio_conservative"] = trades1
    
    # 仓位 2: 平衡型
    trades2 = build_portfolio(manager, "portfolio_balanced", "balanced", top_stocks)
    trades_dict["portfolio_balanced"] = trades2
    
    # 仓位 3: 进取型
    trades3 = build_portfolio(manager, "portfolio_aggressive", "aggressive", top_stocks)
    trades_dict["portfolio_aggressive"] = trades3
    
    # 4. 生成报告
    print("\n" + "="*80)
    print("生成投资报告...")
    report = generate_report(manager, trades_dict)
    
    # 保存报告
    report_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), '投资启动报告.md')
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"报告已保存：{report_file}")
    
    # 5. 显示最终状态
    print("\n" + "="*80)
    print("三账户最终状态")
    print("="*80)
    
    total_assets = 0
    total_initial = 0
    
    for account_id in ["portfolio_conservative", "portfolio_balanced", "portfolio_aggressive"]:
        summary = manager.get_account_summary(account_id)
        total_assets += summary['total_assets']
        total_initial += summary['initial_capital']
        
        print(f"\n【{summary['name']}】")
        print(f"  初始资金：{summary['initial_capital']:>12,.0f}元")
        print(f"  可用现金：{summary['cash']:>12,.0f}元")
        print(f"  持仓市值：{summary['market_value']:>12,.0f}元")
        print(f"  总资产：  {summary['total_assets']:>12,.0f}元")
        print(f"  持仓数量：{summary['position_count']}只")
    
    print("\n" + "="*80)
    print(f"总计：初始{total_initial:,.0f}元 → 资产{total_assets:,.0f}元")
    print("="*80)
    
    return manager, trades_dict


if __name__ == "__main__":
    main()
