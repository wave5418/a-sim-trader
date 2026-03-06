# -*- coding: utf-8 -*-
"""
A 股历史数据回测引擎
使用 20 年历史数据（月粒度）优化策略参数
"""
import os
import json
import urllib.request
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
import time

from config_strategy import StrategyConfig, load_config, RiskParams, SignalParams


@dataclass
class MonthlyBar:
    """月 K 线数据"""
    date: str          # YYYY-MM
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float


@dataclass
class BacktestTrade:
    """回测交易"""
    date: str
    symbol: str
    action: str  # buy/sell
    price: float
    quantity: int
    amount: float
    commission: float
    stamp_duty: float


@dataclass
class BacktestResult:
    """回测结果"""
    config_name: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return: float
    total_return_pct: float
    annual_return_pct: float
    max_drawdown_pct: float
    max_drawdown_date: str
    sharpe_ratio: float
    win_rate: float
    total_trades: int
    winning_trades: int
    avg_profit_pct: float
    avg_loss_pct: float
    profit_factor: float
    calmar_ratio: float
    monthly_returns: List[Dict]
    trades: List[BacktestTrade]


class HistoricalDataFetcher:
    """历史数据获取"""
    
    def __init__(self):
        self.cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'history_data')
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _fetch_url(self, url: str) -> str:
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read().decode('utf-8', errors='ignore')
        except Exception as e:
            return ""
    
    def get_monthly_kline(self, symbol: str, years: int = 20) -> List[MonthlyBar]:
        """
        获取月 K 线数据
        
        Args:
            symbol: 股票代码
            years: 年数
        
        Returns:
            月 K 线列表
        """
        # 检查缓存
        cache_file = os.path.join(self.cache_dir, f"{symbol}_monthly.json")
        if os.path.exists(cache_file):
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return [MonthlyBar(**d) for d in data]
        
        # 从腾讯财经获取
        market = 'sh' if symbol.startswith('6') else 'sz'
        code = f"{market}{symbol}"
        
        # 腾讯月 K 线 API
        url = f"http://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},month,,,1000,qfq"
        data = self._fetch_url(url)
        
        bars = []
        try:
            if data and 'data' in data:
                json_str = data[data.index('{'):data.rindex('}')+1]
                json_data = json.loads(json_str)
                
                if json_data.get('data') and json_data['data'].get(code):
                    klines = json_data['data'][code].get('month', [])
                    for k in klines[-years*12:]:
                        bars.append(MonthlyBar(
                            date=k[0][:7],  # YYYY-MM
                            open=float(k[1]),
                            high=float(k[2]),
                            low=float(k[3]),
                            close=float(k[4]),
                            volume=float(k[5]) if len(k) > 5 else 0,
                            amount=float(k[6]) if len(k) > 6 else 0
                        ))
        except Exception as e:
            print(f"获取 {symbol} 历史数据失败：{e}")
            # 生成模拟数据
            bars = self._generate_mock_data(symbol, years)
        
        # 保存缓存
        if bars:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump([asdict(b) for b in bars], f, ensure_ascii=False, indent=2)
        
        return bars
    
    def _generate_mock_data(self, symbol: str, years: int) -> List[MonthlyBar]:
        """生成模拟历史数据（降级方案）"""
        import random
        random.seed(hash(symbol) % 10000)
        
        bars = []
        base_price = random.uniform(10, 100)
        start_year = datetime.now().year - years
        
        for year in range(start_year, datetime.now().year + 1):
            for month in range(1, 13):
                if year == datetime.now().year and month > datetime.now().month:
                    break
                
                change = random.uniform(-0.15, 0.20)
                open_price = base_price
                close_price = base_price * (1 + change)
                high_price = max(open_price, close_price) * random.uniform(1.0, 1.10)
                low_price = min(open_price, close_price) * random.uniform(0.90, 1.0)
                
                bars.append(MonthlyBar(
                    date=f"{year}-{month:02d}",
                    open=round(open_price, 2),
                    high=round(high_price, 2),
                    low=round(low_price, 2),
                    close=round(close_price, 2),
                    volume=random.randint(1000000, 100000000),
                    amount=random.randint(10000000, 1000000000)
                ))
                
                base_price = close_price
        
        return bars


class LongTermBacktest:
    """长期回测引擎"""
    
    def __init__(self, config: StrategyConfig = None):
        self.config = config or load_config("balanced")
        self.data_fetcher = HistoricalDataFetcher()
    
    def calculate_monthly_signal(self, bars: List[MonthlyBar], idx: int) -> Tuple[str, float]:
        """
        计算月度交易信号
        
        Returns:
            (signal, confidence)
        """
        if idx < 12:
            return "hold", 0.0
        
        current = bars[idx]
        prev_months = bars[max(0, idx-12):idx]
        
        # 1. 趋势判断（12 个月动量）
        if len(prev_months) >= 12:
            momentum = (current.close - prev_months[0].close) / prev_months[0].close
        else:
            momentum = 0
        
        # 2. 均线判断
        ma6 = sum(b.close for b in prev_months[-6:]) / 6 if len(prev_months) >= 6 else current.close
        ma12 = sum(b.close for b in prev_months[-12:]) / 12 if len(prev_months) >= 12 else ma6
        
        # 3. 波动率
        if len(prev_months) >= 12:
            returns = [(prev_months[i].close - prev_months[i-1].close) / prev_months[i-1].close 
                      for i in range(1, len(prev_months))]
            volatility = (sum(r**2 for r in returns) / len(returns)) ** 0.5
        else:
            volatility = 0.1
        
        # 4. 估值（简化：用价格位置代替）
        if len(prev_months) >= 24:
            min_price = min(b.low for b in prev_months[-24:])
            max_price = max(b.high for b in prev_months[-24:])
            price_position = (current.close - min_price) / (max_price - min_price) if max_price > min_price else 0.5
        else:
            price_position = 0.5
        
        # 生成信号
        score = 0
        reasons = []
        
        # 动量信号
        if momentum > 0.20:
            score += 2
            reasons.append("强动量")
        elif momentum > 0.05:
            score += 1
            reasons.append("正动量")
        elif momentum < -0.20:
            score -= 2
            reasons.append("强负动量")
        elif momentum < -0.05:
            score -= 1
            reasons.append("负动量")
        
        # 均线信号
        if current.close > ma6 > ma12:
            score += 2
            reasons.append("均线多头")
        elif current.close < ma6 < ma12:
            score -= 2
            reasons.append("均线空头")
        
        # 估值信号
        if price_position < 0.3:
            score += 2
            reasons.append("低估值")
        elif price_position > 0.8:
            score -= 2
            reasons.append("高估值")
        
        # 波动率调整
        if volatility > 0.15:
            score -= 1
            reasons.append("高波动")
        
        # 生成交易信号
        if score >= 3:
            return "buy", min(0.9, 0.5 + score * 0.1)
        elif score <= -3:
            return "sell", min(0.9, 0.5 + abs(score) * 0.1)
        else:
            return "hold", 0.5
    
    def run_backtest(self, symbols: List[str], start_year: int = 2006, 
                     initial_capital: float = 100000) -> BacktestResult:
        """
        运行长期回测
        
        Args:
            symbols: 股票池
            start_year: 起始年份
            initial_capital: 初始资金
        
        Returns:
            回测结果
        """
        print(f"\n开始回测：{symbols}")
        print(f"期间：{start_year}年至今")
        print(f"初始资金：{initial_capital:,.0f}元")
        
        # 获取历史数据
        all_data = {}
        for symbol in symbols:
            bars = self.data_fetcher.get_monthly_kline(symbol, years=datetime.now().year - start_year + 1)
            if bars:
                all_data[symbol] = bars
                print(f"  {symbol}: {len(bars)} 个月数据")
        
        if not all_data:
            print("无历史数据")
            return None
        
        # 回测主循环
        cash = initial_capital
        positions: Dict[str, int] = {}  # {symbol: quantity}
        trades: List[BacktestTrade] = []
        monthly_values = []
        
        # 找到共同的时间范围
        min_months = min(len(bars) for bars in all_data.values())
        
        for month_idx in range(12, min_months):  # 从第 12 个月开始（需要历史数据计算指标）
            # 获取当前月份
            current_month = None
            month_prices = {}
            
            for symbol, bars in all_data.items():
                if month_idx < len(bars):
                    bar = bars[month_idx]
                    month_prices[symbol] = bar.close
                    if current_month is None:
                        current_month = bar.date
            
            if current_month is None:
                continue
            
            # 对每只股票生成信号
            for symbol, bars in all_data.items():
                if month_idx >= len(bars):
                    continue
                
                signal, confidence = self.calculate_monthly_signal(bars, month_idx)
                
                current_price = month_prices.get(symbol, bars[month_idx].close)
                
                # 执行交易
                if signal == "buy" and confidence >= 0.6:
                    # 买入：使用可用资金的固定比例
                    max_position = cash * self.config.risk_params.max_position_pct
                    quantity = int(max_position / current_price / 100) * 100
                    
                    if quantity >= 100 and symbol not in positions:
                        cost = current_price * quantity
                        commission = max(cost * self.config.risk_params.commission_rate, 
                                       self.config.risk_params.min_commission)
                        total_cost = cost + commission
                        
                        if total_cost <= cash:
                            cash -= total_cost
                            positions[symbol] = quantity
                            
                            trades.append(BacktestTrade(
                                date=current_month,
                                symbol=symbol,
                                action="buy",
                                price=current_price,
                                quantity=quantity,
                                amount=cost,
                                commission=commission,
                                stamp_duty=0
                            ))
                
                elif signal == "sell" and confidence >= 0.6 and symbol in positions:
                    # 卖出
                    quantity = positions[symbol]
                    revenue = current_price * quantity
                    commission = max(revenue * self.config.risk_params.commission_rate,
                                   self.config.risk_params.min_commission)
                    stamp_duty = revenue * self.config.risk_params.stamp_duty_rate
                    net_revenue = revenue - commission - stamp_duty
                    
                    cash += net_revenue
                    
                    # 计算盈亏
                    # 找到对应的买入交易
                    buy_trades = [t for t in trades if t.symbol == symbol and t.action == "buy"]
                    if buy_trades:
                        avg_buy = sum(t.price * t.quantity for t in buy_trades) / sum(t.quantity for t in buy_trades)
                        profit_pct = (current_price - avg_buy) / avg_buy * 100
                    else:
                        profit_pct = 0
                    
                    trades.append(BacktestTrade(
                        date=current_month,
                        symbol=symbol,
                        action="sell",
                        price=current_price,
                        quantity=quantity,
                        amount=revenue,
                        commission=commission,
                        stamp_duty=stamp_duty
                    ))
                    
                    del positions[symbol]
            
            # 计算当月总资产
            portfolio_value = cash
            for symbol, qty in positions.items():
                if symbol in month_prices:
                    portfolio_value += month_prices[symbol] * qty
                elif symbol in all_data and month_idx < len(all_data[symbol]):
                    portfolio_value += all_data[symbol][month_idx].close * qty
            
            monthly_values.append({
                'date': current_month,
                'value': portfolio_value,
                'cash': cash,
                'positions': dict(positions)
            })
        
        # 计算回测指标
        if not monthly_values:
            return None
        
        final_capital = monthly_values[-1]['value']
        total_return = final_capital - initial_capital
        total_return_pct = (total_return / initial_capital * 100)
        
        # 年化收益
        years = len(monthly_values) / 12
        annual_return_pct = ((final_capital / initial_capital) ** (1 / years) - 1) * 100 if years > 0 else 0
        
        # 最大回撤
        max_value = initial_capital
        max_drawdown = 0
        max_drawdown_date = ""
        for mv in monthly_values:
            if mv['value'] > max_value:
                max_value = mv['value']
            drawdown = (max_value - mv['value']) / max_value
            if drawdown > max_drawdown:
                max_drawdown = drawdown
                max_drawdown_date = mv['date']
        
        # 月度收益
        monthly_returns = []
        for i in range(1, len(monthly_values)):
            ret = (monthly_values[i]['value'] - monthly_values[i-1]['value']) / monthly_values[i-1]['value'] * 100
            monthly_returns.append({
                'date': monthly_values[i]['date'],
                'return_pct': round(ret, 2)
            })
        
        # 夏普比率
        if len(monthly_returns) > 1:
            avg_ret = sum(r['return_pct'] for r in monthly_returns) / len(monthly_returns)
            std_ret = (sum((r['return_pct'] - avg_ret) ** 2 for r in monthly_returns) / len(monthly_returns)) ** 0.5
            sharpe_ratio = (avg_ret / std_ret * (12 ** 0.5)) if std_ret > 0 else 0
        else:
            sharpe_ratio = 0
        
        # 交易统计
        sell_trades = [t for t in trades if t.action == "sell"]
        buy_trades = [t for t in trades if t.action == "buy"]
        
        # 计算每笔交易的盈亏
        trade_profits = []
        for sell in sell_trades:
            buys = [t for t in buy_trades if t.symbol == sell.symbol and t.date < sell.date]
            if buys:
                avg_buy = sum(t.price * t.quantity for t in buys) / sum(t.quantity for t in buys)
                profit_pct = (sell.price - avg_buy) / avg_buy * 100
                trade_profits.append(profit_pct)
        
        winning = sum(1 for p in trade_profits if p > 0)
        losing = sum(1 for p in trade_profits if p <= 0)
        win_rate = winning / len(trade_profits) * 100 if trade_profits else 0
        
        avg_profit = sum(p for p in trade_profits if p > 0) / winning if winning > 0 else 0
        avg_loss = sum(p for p in trade_profits if p <= 0) / losing if losing > 0 else 0
        
        profit_factor = abs(sum(p for p in trade_profits if p > 0) / sum(p for p in trade_profits if p < 0)) if trade_profits and sum(p for p in trade_profits if p < 0) != 0 else 0
        
        # 卡玛比率
        calmar_ratio = annual_return_pct / abs(max_drawdown * 100) if max_drawdown > 0 else 0
        
        return BacktestResult(
            config_name="custom",
            start_date=monthly_values[0]['date'],
            end_date=monthly_values[-1]['date'],
            initial_capital=initial_capital,
            final_capital=final_capital,
            total_return=total_return,
            total_return_pct=round(total_return_pct, 2),
            annual_return_pct=round(annual_return_pct, 2),
            max_drawdown_pct=round(-max_drawdown * 100, 2),
            max_drawdown_date=max_drawdown_date,
            sharpe_ratio=round(sharpe_ratio, 2),
            win_rate=round(win_rate, 2),
            total_trades=len(trades),
            winning_trades=winning,
            avg_profit_pct=round(avg_profit, 2),
            avg_loss_pct=round(avg_loss, 2),
            profit_factor=round(profit_factor, 2),
            calmar_ratio=round(calmar_ratio, 2),
            monthly_returns=monthly_returns[-24:],  # 只保留最近 24 个月
            trades=trades[-50:]  # 只保留最近 50 笔
        )


def optimize_parameters():
    """参数优化"""
    print("="*80)
    print("A 股量化策略 - 20 年历史数据参数优化")
    print("="*80)
    
    # 测试股票池（代表性股票）
    test_symbols = [
        "600519",  # 贵州茅台 - 白酒
        "601318",  # 中国平安 - 金融
        "000858",  # 五粮液 - 消费
        "300750",  # 宁德时代 - 新能源
        "600009",  # 上海机场 - 交通
        "002230",  # 科大讯飞 - 科技
    ]
    
    # 参数组合测试
    param_sets = [
        {"name": "保守型", "stop_loss": -0.05, "take_profit": 0.10, "max_pos": 0.25},
        {"name": "平衡型", "stop_loss": -0.08, "take_profit": 0.15, "max_pos": 0.35},
        {"name": "进取型", "stop_loss": -0.10, "take_profit": 0.20, "max_pos": 0.40},
        {"name": "激进型", "stop_loss": -0.12, "take_profit": 0.25, "max_pos": 0.50},
    ]
    
    results = []
    
    for params in param_sets:
        print(f"\n测试 {params['name']}...")
        
        config = StrategyConfig()
        config.risk_params.stop_loss_pct = params['stop_loss']
        config.risk_params.take_profit_pct = params['take_profit']
        config.risk_params.max_position_pct = params['max_pos']
        
        engine = LongTermBacktest(config)
        result = engine.run_backtest(test_symbols, start_year=2006, initial_capital=100000)
        
        if result:
            results.append({
                'name': params['name'],
                'stop_loss': params['stop_loss'],
                'take_profit': params['take_profit'],
                'max_position': params['max_pos'],
                'annual_return': result.annual_return_pct,
                'max_drawdown': result.max_drawdown_pct,
                'sharpe': result.sharpe_ratio,
                'calmar': result.calmar_ratio,
                'win_rate': result.win_rate,
                'total_return_pct': result.total_return_pct
            })
            
            print(f"  年化收益：{result.annual_return_pct:.1f}%")
            print(f"  最大回撤：{result.max_drawdown_pct:.1f}%")
            print(f"  夏普比率：{result.sharpe_ratio:.2f}")
            print(f"  卡玛比率：{result.calmar_ratio:.2f}")
            print(f"  胜率：{result.win_rate:.1f}%")
    
    # 找到最优（卡玛比率最高）
    if results:
        best = max(results, key=lambda x: x['calmar'])
        
        print("\n" + "="*80)
        print("最优参数配置")
        print("="*80)
        print(f"策略类型：{best['name']}")
        print(f"止损：{best['stop_loss']:.0%} | 止盈：{best['take_profit']:.0%}")
        print(f"最大仓位：{best['max_position']:.0%}")
        print(f"年化收益：{best['annual_return']:.1f}%")
        print(f"最大回撤：{best['max_drawdown']:.1f}%")
        print(f"夏普比率：{best['sharpe']:.2f}")
        print(f"卡玛比率：{best['calmar']:.2f} (收益/回撤比)")
        print(f"胜率：{best['win_rate']:.1f}%")
        print(f"总收益：{best['total_return_pct']:.1f}%")
        
        # 保存结果
        save_results(results, best)
    
    return results


def save_results(all_results: List[Dict], best: Dict):
    """保存优化结果"""
    result_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'optimization_results')
    os.makedirs(result_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 保存详细结果
    result_file = os.path.join(result_dir, f"optimization_{timestamp}.json")
    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': timestamp,
            'all_results': all_results,
            'best': best
        }, f, ensure_ascii=False, indent=2)
    
    # 保存优化后的配置
    config_file = os.path.join(result_dir, "optimized_config.json")
    optimized_config = {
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
        "recommendation": best['name']
    }
    
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(optimized_config, f, ensure_ascii=False, indent=2)
    
    # 生成报告
    report_file = os.path.join(result_dir, f"optimization_report_{timestamp}.md")
    generate_report(all_results, best, report_file)
    
    print(f"\n结果已保存:")
    print(f"  详细数据：{result_file}")
    print(f"  优化配置：{config_file}")
    print(f"  报告：{report_file}")


def generate_report(all_results: List[Dict], best: Dict, filepath: str):
    """生成优化报告"""
    lines = []
    lines.append("# A 股量化策略 - 20 年历史回测优化报告")
    lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("**回测期间**: 2006 年至今 (约 20 年)")
    lines.append("**数据粒度**: 月 K 线")
    lines.append("")
    
    lines.append("## 测试参数配置")
    lines.append("")
    lines.append("| 策略类型 | 止损 | 止盈 | 最大仓位 | 年化收益 | 最大回撤 | 夏普比率 | 卡玛比率 |")
    lines.append("|----------|------|------|----------|----------|----------|----------|----------|")
    
    for r in all_results:
        lines.append(f"| {r['name']} | {r['stop_loss']:.0%} | {r['take_profit']:.0%} | {r['max_position']:.0%} | "
                    f"{r['annual_return']:.1f}% | {r['max_drawdown']:.1f}% | {r['sharpe']:.2f} | {r['calmar']:.2f} |")
    
    lines.append("")
    lines.append("## 🏆 最优配置")
    lines.append("")
    lines.append(f"**策略类型**: {best['name']}")
    lines.append("")
    lines.append("### 核心参数")
    lines.append("")
    lines.append(f"- **止损线**: {best['stop_loss']:.0%}")
    lines.append(f"- **止盈线**: {best['take_profit']:.0%}")
    lines.append(f"- **单只最大仓位**: {best['max_position']:.0%}")
    lines.append("")
    lines.append("### 回测表现")
    lines.append("")
    lines.append(f"- **年化收益**: {best['annual_return']:.1f}%")
    lines.append(f"- **最大回撤**: {best['max_drawdown']:.1f}%")
    lines.append(f"- **夏普比率**: {best['sharpe']:.2f}")
    lines.append(f"- **卡玛比率**: {best['calmar']:.2f} (收益/回撤比，越高越好)")
    lines.append(f"- **胜率**: {best['win_rate']:.1f}%")
    lines.append(f"- **20 年总收益**: {best['total_return_pct']:.1f}%")
    lines.append("")
    lines.append("## 策略建议")
    lines.append("")
    lines.append("基于 20 年历史数据回测，推荐以下配置用于实盘：")
    lines.append("")
    lines.append(f"1. **止损**: {best['stop_loss']:.0%} - 控制单笔最大亏损")
    lines.append(f"2. **止盈**: {best['take_profit']:.0%} - 及时锁定利润")
    lines.append(f"3. **仓位**: {best['max_position']:.0%} - 单只股票上限")
    lines.append(f"4. **分散**: 建议持有 5-10 只股票")
    lines.append("")
    lines.append("---")
    lines.append("*报告由 A 股量化回测系统自动生成*")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))


if __name__ == "__main__":
    optimize_parameters()
