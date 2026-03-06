# -*- coding: utf-8 -*-
"""
A 股交易策略模块 v2
价值投资 + 量化交易，参数可优化
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from trader import AShareTrader, create_trader
from data_source import get_data_source
from config_strategy import load_config, StrategyConfig
from quant_analyzer import QuantAnalyzer, AnalysisResult


class TradingStrategy:
    """交易策略 v2 - 量化 + 价值投资"""
    
    def __init__(self, trader: AShareTrader = None, config: StrategyConfig = None):
        self.trader = trader or create_trader()
        self.config = config or load_config("balanced")
        self.analyzer = QuantAnalyzer(self.config)
        self.log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
        os.makedirs(self.log_dir, exist_ok=True)
    
    def _get_today(self) -> str:
        return datetime.now().strftime('%Y-%m-%d')
    
    def _log(self, message: str, level: str = 'INFO'):
        """记录日志"""
        today = self._get_today()
        log_file = os.path.join(self.log_dir, f'{today}.md')
        
        timestamp = datetime.now().strftime('%H:%M:%S')
        entry = f"[{timestamp}] [{level}] {message}\n"
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(entry)
        
        print(entry.strip())
    
    def analyze_stock(self, symbol: str) -> AnalysisResult:
        """
        分析股票（量化引擎）
        
        返回:
        AnalysisResult 包含:
        - value_score: 价值评分 0-100
        - technical_score: 技术评分 0-100
        - total_score: 综合评分
        - signal: buy/sell/hold
        - confidence: 置信度 0-1
        - target_price: 目标价
        - stop_price: 止损价
        - reasons: 分析理由
        """
        return self.analyzer.analyze_stock(symbol)
    
    def execute_decision(self, analysis: AnalysisResult, session: str) -> Dict:
        """
        执行交易决策（量化版）
        """
        if analysis.signal == 'hold':
            return {'action': 'none', 'reason': '持有'}
        
        symbol = analysis.symbol
        price = analysis.price
        
        if analysis.signal == 'buy':
            # 检查置信度
            if analysis.confidence < self.config.signal_params.buy_confidence_threshold:
                return {'action': 'none', 'reason': f'置信度不足 ({analysis.confidence})'}
            
            # 计算可买数量
            summary = self.trader.get_portfolio_summary()
            available_cash = summary['cash']
            
            if available_cash < 1000:
                return {'action': 'none', 'reason': f'资金不足 ({available_cash:.0f}元)'}
            
            # 按建议仓位买入
            buy_amount = available_cash * analysis.position_pct
            quantity = int(buy_amount / price / 100) * 100
            
            if quantity < 100:
                quantity = 100
                cost = price * quantity * 1.001
                if cost > available_cash:
                    return {'action': 'none', 'reason': '资金不足 1 手'}
            
            result = self.trader.buy(symbol, price, quantity, comment=f"{session}盘买入|{analysis.reasons[0] if analysis.reasons else ''}")
            
            if result.get('success'):
                reasons_str = '; '.join(analysis.reasons[:3])
                self._log(f"买入 {symbol} x{quantity} @ {price:.2f}元 | 成本:{result['total_cost']:.2f}元 | V:{analysis.value_score} T:{analysis.technical_score} | {reasons_str}", 'TRADE')
                return {'action': 'buy', 'result': result, 'analysis': analysis}
            else:
                self._log(f"买入失败：{result.get('error')}", 'ERROR')
                return {'action': 'none', 'reason': result.get('error')}
        
        elif analysis.signal == 'sell':
            # 检查持仓
            positions = self.trader.get_positions()
            pos = next((p for p in positions if p['symbol'] == symbol), None)
            
            if not pos:
                return {'action': 'none', 'reason': '无持仓'}
            
            # 全部卖出
            result = self.trader.sell(symbol, price, pos['quantity'], comment=f"{session}盘卖出|{analysis.reasons[0] if analysis.reasons else ''}")
            
            if result.get('success'):
                reasons_str = '; '.join(analysis.reasons[:3])
                self._log(f"卖出 {symbol} x{pos['quantity']} @ {price:.2f}元 | 盈亏:{result['profit']:.2f}元 | V:{analysis.value_score} T:{analysis.technical_score} | {reasons_str}", 'TRADE')
                return {'action': 'sell', 'result': result, 'analysis': analysis}
            else:
                self._log(f"卖出失败：{result.get('error')}", 'ERROR')
                return {'action': 'none', 'reason': result.get('error')}
        
        return {'action': 'none', 'reason': '未知'}
    
    def run_session(self, session: str) -> Dict:
        """
        运行一次交易会话（量化版）
        """
        self._log(f"\n=== {session}盘交易开始 ===", 'SESSION')
        
        # 获取当前持仓 + 股票池
        positions = self.trader.get_positions()
        symbols = list(set([p['symbol'] for p in positions] + list(self.config.stock_pool)))
        
        results = []
        
        # 分析每只股票
        for symbol in symbols:
            analysis = self.analyze_stock(symbol)
            
            self._log(f"分析 {symbol} {analysis.name}: {analysis.signal.upper()} (V:{analysis.value_score} T:{analysis.technical_score} 综合:{analysis.total_score}) | 置信度:{analysis.confidence}", 'ANALYSIS')
            
            # 只执行高置信度决策
            if analysis.confidence >= self.config.signal_params.buy_confidence_threshold:
                result = self.execute_decision(analysis, session)
                results.append({
                    'symbol': symbol,
                    'analysis': analysis,
                    'execution': result
                })
        
        # 输出账户状态
        summary = self.trader.get_portfolio_summary()
        self._log(f"账户状态：总资产{summary['total_assets']:.2f}元 | 盈亏{summary['total_return']:.2f}元 ({summary['total_return_pct']:+.2f}%)", 'STATUS')
        
        self._log(f"=== {session}盘交易结束 ===\n", 'SESSION')
        
        return {
            'session': session,
            'time': datetime.now().isoformat(),
            'results': results,
            'summary': summary
        }


def run_trading_session(session: str = None):
    """运行交易会话（供定时任务调用）"""
    strategy = TradingStrategy()
    
    # 自动判断时段
    if session is None:
        now = datetime.now().time()
        from datetime import time
        if time(9, 25) <= now <= time(9, 35):
            session = 'morning'
        elif time(13, 0) <= now <= time(13, 10):
            session = 'afternoon'
        elif time(14, 50) <= now <= time(15, 0):
            session = 'close'
        else:
            print("当前非交易时段")
            return
    
    result = strategy.run_session(session)
    return result


if __name__ == "__main__":
    import sys
    session = sys.argv[1] if len(sys.argv) > 1 else None
    run_trading_session(session)
