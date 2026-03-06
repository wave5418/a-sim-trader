# -*- coding: utf-8 -*-
"""
策略回测引擎
用于验证和优化策略参数
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from dataclasses import dataclass, asdict

from config_strategy import StrategyConfig, load_config
from quant_analyzer import QuantAnalyzer, AnalysisResult
from trader import AShareTrader


@dataclass
class BacktestTrade:
    """回测交易记录"""
    date: str
    symbol: str
    action: str  # buy/sell
    price: float
    quantity: int
    amount: float
    commission: float
    reason: str


@dataclass
class BacktestResult:
    """回测结果"""
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return: float
    total_return_pct: float
    annual_return_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    win_rate: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_profit: float
    avg_loss: float
    trades: List[BacktestTrade]
    daily_values: List[Dict]


class BacktestEngine:
    """回测引擎"""
    
    def __init__(self, config: StrategyConfig = None):
        self.config = config or load_config("balanced")
        self.analyzer = QuantAnalyzer(config)
    
    def run_backtest(self, symbols: List[str], days: int = 60, 
                     initial_capital: float = 10000) -> BacktestResult:
        """
        运行回测
        
        Args:
            symbols: 股票池
            days: 回测天数
            initial_capital: 初始资金
        
        Returns:
            回测结果
        """
        print(f"开始回测：{symbols} ({days}天)")
        print(f"初始资金：{initial_capital:,.0f}元")
        
        # 初始化
        cash = initial_capital
        positions: Dict[str, int] = {}  # {symbol: quantity}
        trades: List[BacktestTrade] = []
        daily_values = []
        
        start_date = datetime.now() - timedelta(days=days)
        end_date = datetime.now()
        
        # 模拟每日交易
        for day_offset in range(days):
            current_date = start_date + timedelta(days=day_offset)
            
            # 跳过周末
            if current_date.weekday() >= 5:
                continue
            
            date_str = current_date.strftime('%Y-%m-%d')
            
            # 分析每只股票
            for symbol in symbols:
                result = self.analyzer.analyze_stock(symbol)
                
                if result.signal == "buy" and result.confidence >= self.config.signal_params.buy_confidence_threshold:
                    # 买入信号
                    if symbol not in positions or positions[symbol] == 0:
                        # 检查资金
                        max_buy = cash * self.config.risk_params.max_position_pct
                        quantity = int(max_buy / result.price / 100) * 100
                        
                        if quantity >= 100:
                            cost = result.price * quantity
                            commission = max(cost * self.config.risk_params.commission_rate, 
                                           self.config.risk_params.min_commission)
                            total_cost = cost + commission
                            
                            if total_cost <= cash:
                                cash -= total_cost
                                positions[symbol] = positions.get(symbol, 0) + quantity
                                
                                trades.append(BacktestTrade(
                                    date=date_str,
                                    symbol=symbol,
                                    action="buy",
                                    price=result.price,
                                    quantity=quantity,
                                    amount=cost,
                                    commission=commission,
                                    reason=f"买入信号 (置信度:{result.confidence})"
                                ))
                
                elif result.signal == "sell" and symbol in positions and positions[symbol] > 0:
                    # 卖出信号
                    quantity = positions[symbol]
                    revenue = result.price * quantity
                    commission = max(revenue * self.config.risk_params.commission_rate,
                                   self.config.risk_params.min_commission)
                    stamp_duty = revenue * self.config.risk_params.stamp_duty_rate
                    net_revenue = revenue - commission - stamp_duty
                    
                    cash += net_revenue
                    
                    trades.append(BacktestTrade(
                        date=date_str,
                        symbol=symbol,
                        action="sell",
                        price=result.price,
                        quantity=quantity,
                        amount=revenue,
                        commission=commission + stamp_duty,
                        reason=f"卖出信号 (置信度:{result.confidence})"
                    ))
                    
                    positions[symbol] = 0
            
            # 计算当日总资产
            portfolio_value = cash
            for symbol, qty in positions.items():
                result = self.analyzer.analyze_stock(symbol)
                portfolio_value += result.price * qty
            
            daily_values.append({
                'date': date_str,
                'value': portfolio_value,
                'cash': cash,
                'positions': dict(positions)
            })
        
        # 计算回测结果
        final_capital = daily_values[-1]['value'] if daily_values else initial_capital
        total_return = final_capital - initial_capital
        total_return_pct = (total_return / initial_capital * 100) if initial_capital > 0 else 0
        
        # 年化收益
        years = days / 252
        annual_return_pct = ((final_capital / initial_capital) ** (1 / years) - 1) * 100 if years > 0 else 0
        
        # 最大回撤
        max_value = initial_capital
        max_drawdown = 0
        for dv in daily_values:
            if dv['value'] > max_value:
                max_value = dv['value']
            drawdown = (max_value - dv['value']) / max_value
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        # 交易统计
        buy_trades = [t for t in trades if t.action == "buy"]
        sell_trades = [t for t in trades if t.action == "sell"]
        
        # 计算盈亏
        trade_profits = []
        for sell in sell_trades:
            # 找到对应的买入
            matching_buys = [b for b in buy_trades if b.symbol == sell.symbol and b.date < sell.date]
            if matching_buys:
                avg_buy_price = sum(b.price * b.quantity for b in matching_buys) / sum(b.quantity for b in matching_buys)
                profit = (sell.price - avg_buy_price) * sell.quantity - sell.commission
                trade_profits.append(profit)
        
        winning_trades = sum(1 for p in trade_profits if p > 0)
        losing_trades = sum(1 for p in trade_profits if p <= 0)
        win_rate = winning_trades / len(trade_profits) * 100 if trade_profits else 0
        
        avg_profit = sum(p for p in trade_profits if p > 0) / winning_trades if winning_trades > 0 else 0
        avg_loss = sum(p for p in trade_profits if p <= 0) / losing_trades if losing_trades > 0 else 0
        
        # 夏普比率 (简化计算)
        if len(daily_values) > 1:
            daily_returns = [(daily_values[i]['value'] / daily_values[i-1]['value'] - 1) 
                           for i in range(1, len(daily_values))]
            avg_daily_return = sum(daily_returns) / len(daily_returns)
            std_daily_return = (sum((r - avg_daily_return) ** 2 for r in daily_returns) / len(daily_returns)) ** 0.5
            sharpe_ratio = (avg_daily_return / std_daily_return * (252 ** 0.5)) if std_daily_return > 0 else 0
        else:
            sharpe_ratio = 0
        
        return BacktestResult(
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d'),
            initial_capital=initial_capital,
            final_capital=final_capital,
            total_return=total_return,
            total_return_pct=round(total_return_pct, 2),
            annual_return_pct=round(annual_return_pct, 2),
            max_drawdown_pct=round(-max_drawdown * 100, 2),
            sharpe_ratio=round(sharpe_ratio, 2),
            win_rate=round(win_rate, 2),
            total_trades=len(trades),
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            avg_profit=round(avg_profit, 2),
            avg_loss=round(avg_loss, 2),
            trades=trades,
            daily_values=daily_values
        )
    
    def optimize_params(self, symbols: List[str], days: int = 30) -> Dict:
        """
        参数优化
        测试不同参数组合，找到最优配置
        """
        print("\n开始参数优化...")
        
        # 测试不同的止损/止盈组合
        param_combinations = [
            {"stop_loss": -0.05, "take_profit": 0.10, "name": "保守"},
            {"stop_loss": -0.08, "take_profit": 0.15, "name": "平衡"},
            {"stop_loss": -0.10, "take_profit": 0.20, "name": "进取"},
            {"stop_loss": -0.12, "take_profit": 0.25, "name": "激进"},
        ]
        
        results = []
        
        for params in param_combinations:
            config = load_config("balanced")
            config.risk_params.stop_loss_pct = params["stop_loss"]
            config.risk_params.take_profit_pct = params["take_profit"]
            
            engine = BacktestEngine(config)
            result = engine.run_backtest(symbols, days)
            
            results.append({
                "name": params["name"],
                "stop_loss": params["stop_loss"],
                "take_profit": params["take_profit"],
                "return_pct": result.total_return_pct,
                "max_drawdown": result.max_drawdown_pct,
                "sharpe": result.sharpe_ratio,
                "win_rate": result.win_rate
            })
            
            print(f"  {params['name']}: 收益{result.total_return_pct:.1f}% | 回撤{result.max_drawdown_pct:.1f}% | 夏普{result.sharpe_ratio:.2f}")
        
        # 找到最优（夏普比率最高）
        best = max(results, key=lambda x: x['sharpe'])
        
        print(f"\n最优配置：{best['name']}")
        print(f"  止损:{best['stop_loss']:.0%} 止盈:{best['take_profit']:.0%}")
        print(f"  收益:{best['return_pct']:.1f}% 夏普:{best['sharpe']:.2f}")
        
        return {
            "best": best,
            "all_results": results
        }


def run_backtest():
    """运行回测（命令行入口）"""
    config = load_config("balanced")
    engine = BacktestEngine(config)
    
    symbols = ["002230", "600009", "600028"]
    result = engine.run_backtest(symbols, days=30)
    
    print("\n" + "="*50)
    print("回测结果")
    print("="*50)
    print(f"期间：{result.start_date} ~ {result.end_date}")
    print(f"初始资金：{result.initial_capital:,.0f}元")
    print(f"最终资金：{result.final_capital:,.0f}元")
    print(f"总收益：{result.total_return:,.0f}元 ({result.total_return_pct:+.1f}%)")
    print(f"年化收益：{result.annual_return_pct:+.1f}%")
    print(f"最大回撤：{result.max_drawdown_pct:.1f}%")
    print(f"夏普比率：{result.sharpe_ratio:.2f}")
    print(f"胜率：{result.win_rate:.1f}%")
    print(f"交易次数：{result.total_trades} (赢{result.winning_trades} 输{result.losing_trades})")
    print("="*50)
    
    # 保存结果
    result_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backtest_result.json')
    with open(result_file, 'w', encoding='utf-8') as f:
        # 转换 dataclass 为 dict
        result_dict = asdict(result)
        result_dict['daily_values'] = result_dict['daily_values'][-10:]  # 只保留最后 10 天
        json.dump(result_dict, f, ensure_ascii=False, indent=2)
    
    print(f"\n详细结果已保存：{result_file}")


if __name__ == "__main__":
    run_backtest()
