# -*- coding: utf-8 -*-
"""
交易日志与复盘系统
记录每笔交易，定期复盘学习
"""
import os
import json
from datetime import datetime
from typing import List, Dict

from trader import create_trader


class TradingJournal:
    """交易日志"""
    
    def __init__(self):
        self.trader = create_trader()
        self.log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
        os.makedirs(self.log_dir, exist_ok=True)
    
    def _get_today(self) -> str:
        return datetime.now().strftime('%Y-%m-%d')
    
    def get_daily_summary(self, date: str = None) -> Dict:
        """获取每日总结"""
        date = date or self._get_today()
        log_file = os.path.join(self.log_dir, f'{date}.md')
        
        if not os.path.exists(log_file):
            return {'error': '无今日日志'}
        
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析日志
        trades = []
        for line in content.split('\n'):
            if '[TRADE]' in line:
                trades.append(line)
        
        return {
            'date': date,
            'trade_count': len(trades),
            'trades': trades,
            'full_log': content
        }
    
    def generate_daily_report(self) -> str:
        """生成每日报告"""
        summary = self.trader.get_portfolio_summary()
        positions = self.trader.get_positions()
        trades = self.trader.get_trade_history(50)
        
        report = []
        report.append("# 交易日报")
        report.append(f"日期：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        report.append("")
        
        report.append("## 账户概览")
        report.append(f"- 总资产：{summary['total_assets']:,.2f} 元")
        report.append(f"- 现金：{summary['cash']:,.2f} 元")
        report.append(f"- 持仓市值：{summary['market_value']:,.2f} 元")
        report.append(f"- 总盈亏：{summary['total_return']:,.2f} 元 ({summary['total_return_pct']:+.2f}%)")
        report.append("")
        
        report.append("## 当前持仓")
        if positions:
            report.append("| 代码 | 名称 | 数量 | 成本价 | 现价 | 盈亏 |")
            report.append("|------|------|------|--------|------|------|")
            for pos in positions:
                report.append(f"| {pos['symbol']} | {pos['name']} | {pos['quantity']} | {pos['avg_price']:.2f} | {pos['current_price']:.2f} | {pos['profit']:+.2f}元 |")
        else:
            report.append("无持仓")
        report.append("")
        
        report.append("## 今日交易")
        today = self._get_today()
        today_trades = [t for t in trades if t.get('time', '').startswith(today)]
        
        if today_trades:
            for t in today_trades:
                action = "[买入]" if t.get('type') == 'buy' else "[卖出]"
                report.append(f"- {action} {t.get('symbol')} x{t.get('quantity')} @ {t.get('price'):.2f}元")
                if t.get('comment'):
                    report.append(f"  > {t.get('comment')}")
        else:
            report.append("今日无交易")
        report.append("")
        
        report.append("## 学习记录")
        log_file = os.path.join(self.log_dir, f'{today}.md')
        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                log_content = f.read()
            # 提取 ANALYSIS 和 SIGNAL 行
            for line in log_content.split('\n'):
                if '[ANALYSIS]' in line or '[SIGNAL]' in line:
                    report.append(f"- {line.strip()}")
        report.append("")
        
        report.append("---")
        report.append("*报告由 A 股模拟交易器自动生成*")
        
        return '\n'.join(report)
    
    def save_daily_report(self):
        """保存每日报告"""
        report = self.generate_daily_report()
        date = self._get_today()
        report_file = os.path.join(self.log_dir, f'{date}_report.md')
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"日报已保存：{report_file}")
        return report_file
    
    def get_weekly_summary(self) -> Dict:
        """获取周总结"""
        from datetime import timedelta
        
        today = datetime.now()
        week_start = today - timedelta(days=today.weekday())
        
        all_trades = self.trader.get_trade_history(200)
        week_trades = []
        
        for t in all_trades:
            trade_date = t.get('time', '')[:10]
            if trade_date >= week_start.strftime('%Y-%m-%d'):
                week_trades.append(t)
        
        buy_count = sum(1 for t in week_trades if t.get('type') == 'buy')
        sell_count = sum(1 for t in week_trades if t.get('type') == 'sell')
        total_profit = sum(t.get('profit', 0) for t in week_trades if t.get('type') == 'sell')
        
        return {
            'week_start': week_start.strftime('%Y-%m-%d'),
            'trade_count': len(week_trades),
            'buy_count': buy_count,
            'sell_count': sell_count,
            'total_profit': total_profit,
            'trades': week_trades
        }


def generate_report():
    """生成并保存日报"""
    journal = TradingJournal()
    return journal.save_daily_report()


if __name__ == "__main__":
    journal = TradingJournal()
    print(journal.generate_daily_report())
