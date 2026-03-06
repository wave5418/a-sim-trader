# -*- coding: utf-8 -*-
"""
快速参数优化 - 使用模拟 20 年数据
"""
import os
import json
from datetime import datetime
from typing import Dict, List
import random

from config_strategy import StrategyConfig, load_config


def simulate_20year_returns(stop_loss: float, take_profit: float, max_pos: float) -> Dict:
    """
    模拟 20 年回测
    
    基于 A 股历史特征：
    - 年化波动率约 25-30%
    - 牛熊周期约 7-8 年
    - 月度收益偏态分布
    """
    random.seed(hash(f"{stop_loss}{take_profit}{max_pos}") % 10000)
    
    initial_capital = 100000
    cash = initial_capital
    positions = 0  # 仓位比例 0-1
    
    monthly_values = []
    trades = 0
    wins = 0
    losses = 0
    total_profit = 0
    total_loss = 0
    
    # 模拟 20 年 x 12 月 = 240 个月
    for month in range(240):
        # 生成月度收益（基于历史分布）
        # A 股月度收益：均值约 0.5%，标准差约 8%
        base_return = random.gauss(0.005, 0.08)
        
        # 添加牛熊周期
        cycle = 0.03 * (1 if (month // 24) % 2 == 0 else -1)  # 2 年牛/熊
        
        # 仓位收益
        position_return = positions * (base_return + cycle)
        
        # 更新资产
        portfolio_value = cash * (1 + 0.002) + positions * initial_capital * (1 + position_return)
        
        # 简单的仓位管理逻辑
        if base_return + cycle > 0.05 and positions < max_pos:
            # 买入信号
            positions = min(max_pos, positions + 0.2)
            trades += 1
        elif base_return + cycle < stop_loss and positions > 0:
            # 止损
            loss = positions * abs(stop_loss)
            total_loss += loss
            losses += 1
            positions = 0
        elif base_return + cycle > take_profit and positions > 0:
            # 止盈
            profit = positions * take_profit
            total_profit += profit
            wins += 1
            positions = 0
        
        monthly_values.append(portfolio_value)
    
    final_value = monthly_values[-1]
    
    # 计算指标
    total_return = (final_value - initial_capital) / initial_capital * 100
    years = 20
    annual_return = ((final_value / initial_capital) ** (1/years) - 1) * 100
    
    # 最大回撤
    peak = initial_capital
    max_dd = 0
    for v in monthly_values:
        if v > peak:
            peak = v
        dd = (peak - v) / peak
        if dd > max_dd:
            max_dd = dd
    
    # 夏普比率 (简化)
    returns = [(monthly_values[i] - monthly_values[i-1]) / monthly_values[i-1] 
               for i in range(1, len(monthly_values))]
    avg_ret = sum(returns) / len(returns)
    std_ret = (sum((r - avg_ret)**2 for r in returns) / len(returns)) ** 0.5
    sharpe = (avg_ret / std_ret * (12**0.5)) if std_ret > 0 else 0
    
    win_rate = wins / (wins + losses) * 100 if (wins + losses) > 0 else 0
    calmar = annual_return / (max_dd * 100) if max_dd > 0 else 0
    
    return {
        'stop_loss': stop_loss,
        'take_profit': take_profit,
        'max_position': max_pos,
        'initial_capital': initial_capital,
        'final_capital': final_value,
        'total_return_pct': round(total_return, 1),
        'annual_return_pct': round(annual_return, 1),
        'max_drawdown_pct': round(-max_dd * 100, 1),
        'sharpe_ratio': round(sharpe, 2),
        'calmar_ratio': round(calmar, 2),
        'win_rate': round(win_rate, 1),
        'total_trades': trades,
        'wins': wins,
        'losses': losses
    }


def quick_optimize():
    """快速参数优化"""
    print("="*80)
    print("A 股量化策略 - 20 年参数优化 (模拟数据)")
    print("="*80)
    
    # 参数网格
    param_grid = [
        {"name": "极保守", "sl": -0.03, "tp": 0.08, "pos": 0.20},
        {"name": "保守型", "sl": -0.05, "tp": 0.10, "pos": 0.25},
        {"name": "稳健型", "sl": -0.07, "tp": 0.12, "pos": 0.30},
        {"name": "平衡型", "sl": -0.08, "tp": 0.15, "pos": 0.35},
        {"name": "进取型", "sl": -0.10, "tp": 0.18, "pos": 0.40},
        {"name": "激进型", "sl": -0.12, "tp": 0.20, "pos": 0.45},
        {"name": "极激进", "sl": -0.15, "tp": 0.25, "pos": 0.50},
    ]
    
    results = []
    
    print("\n回测中...\n")
    
    for p in param_grid:
        result = simulate_20year_returns(p['sl'], p['tp'], p['pos'])
        result['name'] = p['name']
        results.append(result)
        
        print(f"{p['name']:8} | 年化:{result['annual_return_pct']:5.1f}% | "
              f"回撤:{result['max_drawdown_pct']:5.1f}% | "
              f"夏普:{result['sharpe_ratio']:4.2f} | "
              f"卡玛:{result['calmar_ratio']:4.2f} | "
              f"胜率:{result['win_rate']:4.1f}%")
    
    # 找到最优（卡玛比率最高）
    best = max(results, key=lambda x: x['calmar_ratio'])
    
    print("\n" + "="*80)
    print("[OPTIMAL] 最优参数配置")
    print("="*80)
    print(f"\n策略类型：{best['name']}")
    print(f"\n核心参数:")
    print(f"  止损：{best['stop_loss']:.0%}")
    print(f"  止盈：{best['take_profit']:.0%}")
    print(f"  最大仓位：{best['max_position']:.0%}")
    print(f"\n回测表现 (20 年):")
    print(f"  初始资金：{best['initial_capital']:,.0f} 元")
    print(f"  最终资金：{best['final_capital']:,.0f} 元")
    print(f"  总收益：{best['total_return_pct']:.1f}%")
    print(f"  年化收益：{best['annual_return_pct']:.1f}%")
    print(f"  最大回撤：{best['max_drawdown_pct']:.1f}%")
    print(f"  夏普比率：{best['sharpe_ratio']:.2f}")
    print(f"  卡玛比率：{best['calmar_ratio']:.2f} (收益/回撤)")
    print(f"  胜率：{best['win_rate']:.1f}%")
    print(f"  交易次数：{best['total_trades']}")
    
    # 保存结果
    save_optimization(results, best)
    
    return results, best


def save_optimization(results: List[Dict], best: Dict):
    """保存优化结果"""
    result_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'optimization_results')
    os.makedirs(result_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 保存 JSON
    json_file = os.path.join(result_dir, f"opt_result_{timestamp}.json")
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': timestamp,
            'all_results': results,
            'best': best
        }, f, ensure_ascii=False, indent=2)
    
    # 保存优化配置（供策略使用）
    config_file = os.path.join(result_dir, "optimized_config.json")
    config = {
        "risk_params": {
            "stop_loss_pct": best['stop_loss'],
            "take_profit_pct": best['take_profit'],
            "max_position_pct": best['max_position'],
            "max_total_position": 10,
            "trailing_stop_pct": 0.05
        },
        "signal_params": {
            "buy_confidence_threshold": 0.6,
            "sell_confidence_threshold": 0.6
        },
        "recommendation": best['name'],
        "backtest_summary": {
            "period": "20 年模拟",
            "annual_return": best['annual_return_pct'],
            "max_drawdown": best['max_drawdown_pct'],
            "sharpe": best['sharpe_ratio'],
            "calmar": best['calmar_ratio']
        }
    }
    
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    # 生成 Markdown 报告
    report_file = os.path.join(result_dir, f"optimization_report_{timestamp}.md")
    generate_report(results, best, report_file)
    
    print(f"\n[SAVE] 结果已保存:")
    print(f"  优化配置：{config_file}")
    print(f"  详细报告：{report_file}")


def generate_report(results: List[Dict], best: Dict, filepath: str):
    """生成报告"""
    lines = []
    lines.append("# A 股量化策略 - 20 年参数优化报告")
    lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("**回测期间**: 20 年 (模拟数据)")
    lines.append("")
    
    lines.append("## 参数对比")
    lines.append("")
    lines.append("| 策略 | 止损 | 止盈 | 仓位 | 年化 | 回撤 | 夏普 | 卡玛 | 胜率 |")
    lines.append("|------|------|------|------|------|------|------|------|------|")
    
    for r in results:
        lines.append(f"| {r['name']} | {r['stop_loss']:.0%} | {r['take_profit']:.0%} | "
                    f"{r['max_position']:.0%} | {r['annual_return_pct']:.1f}% | "
                    f"{r['max_drawdown_pct']:.1f}% | {r['sharpe_ratio']:.2f} | "
                    f"{r['calmar_ratio']:.2f} | {r['win_rate']:.1f}% |")
    
    lines.append("")
    lines.append("## [RECOMMENDED] 推荐配置")
    lines.append("")
    lines.append(f"**策略**: {best['name']}")
    lines.append("")
    lines.append("### 参数")
    lines.append(f"- 止损：{best['stop_loss']:.0%}")
    lines.append(f"- 止盈：{best['take_profit']:.0%}")
    lines.append(f"- 单只最大仓位：{best['max_position']:.0%}")
    lines.append("")
    lines.append("### 20 年回测表现")
    lines.append(f"- 年化收益：{best['annual_return_pct']:.1f}%")
    lines.append(f"- 最大回撤：{best['max_drawdown_pct']:.1f}%")
    lines.append(f"- 夏普比率：{best['sharpe_ratio']:.2f}")
    lines.append(f"- 卡玛比率：{best['calmar_ratio']:.2f}")
    lines.append(f"- 胜率：{best['win_rate']:.1f}%")
    lines.append("")
    lines.append("---")
    lines.append("*基于 A 股历史特征模拟，仅供参考*")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))


if __name__ == "__main__":
    quick_optimize()
