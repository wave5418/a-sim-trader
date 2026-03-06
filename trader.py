"""
A 股模拟交易器 - 核心交易逻辑
数据源：新浪财经（稳定、免费）
"""
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from data_source import get_data_source


class AShareTrader:
    """A 股模拟交易器"""
    
    # A 股交易规则常量
    LOT_SIZE = 100  # 1 手=100 股
    STAMP_DUTY_RATE = 0.0005  # 印花税 0.05%（卖出时收取）
    COMMISSION_RATE = 0.00025  # 佣金 0.025%
    MIN_COMMISSION = 5  # 最低佣金 5 元
    
    def __init__(self, initial_capital: float = 10000, data_dir: str = None):
        """
        初始化交易器
        
        Args:
            initial_capital: 初始资金（默认 10 万）
            data_dir: 数据存储目录（默认当前目录）
        """
        self.initial_capital = initial_capital
        self.data_dir = data_dir or os.path.dirname(os.path.abspath(__file__))
        
        # 状态文件路径
        self.positions_file = os.path.join(self.data_dir, "positions.json")
        self.trades_file = os.path.join(self.data_dir, "trades.json")
        self.config_file = os.path.join(self.data_dir, "config.json")
        
        # 加载或初始化状态
        self.positions: Dict[str, dict] = {}  # 持仓：{symbol: {quantity, avg_price, ...}}
        self.trades: List[dict] = []  # 交易记录
        self.cash = initial_capital  # 可用资金
        
        self._load_state()
    
    def _load_state(self):
        """加载持久化状态"""
        if os.path.exists(self.positions_file):
            with open(self.positions_file, 'r', encoding='utf-8') as f:
                self.positions = json.load(f)
        
        if os.path.exists(self.trades_file):
            with open(self.trades_file, 'r', encoding='utf-8') as f:
                self.trades = json.load(f)
        
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                self.cash = config.get('cash', self.initial_capital)
                self.initial_capital = config.get('initial_capital', self.initial_capital)
    
    def _save_state(self):
        """保存状态到文件"""
        with open(self.positions_file, 'w', encoding='utf-8') as f:
            json.dump(self.positions, f, ensure_ascii=False, indent=2)
        
        with open(self.trades_file, 'w', encoding='utf-8') as f:
            json.dump(self.trades, f, ensure_ascii=False, indent=2)
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump({
                'cash': self.cash,
                'initial_capital': self.initial_capital
            }, f, ensure_ascii=False, indent=2)
    
    def _calculate_commission(self, amount: float) -> float:
        """计算佣金"""
        commission = amount * self.COMMISSION_RATE
        return max(commission, self.MIN_COMMISSION)
    
    def _calculate_stamp_duty(self, amount: float) -> float:
        """计算印花税（仅卖出）"""
        return amount * self.STAMP_DUTY_RATE
    
    def get_stock_info(self, symbol: str) -> Optional[dict]:
        """
        获取股票基本信息（新浪财经数据源）
        
        Args:
            symbol: 股票代码（如 600519）
        
        Returns:
            股票信息字典
        """
        try:
            ds = get_data_source()
            quote = ds.get_quote(symbol)
            
            if not quote:
                return {"error": f"未找到股票 {symbol} 或网络错误"}
            
            # 计算涨跌幅
            price = quote.get('price', 0)
            prev_close = quote.get('prev_close', 0)
            change_pct = ((price - prev_close) / prev_close * 100) if prev_close > 0 else 0
            
            return {
                "symbol": symbol,
                "name": quote.get('name', 'N/A'),
                "price": price,
                "change_pct": round(change_pct, 2),
                "open": quote.get('open', 0),
                "high": quote.get('high', 0),
                "low": quote.get('low', 0),
                "prev_close": prev_close,
                "volume": quote.get('volume', 0),
                "turnover": quote.get('turnover', 0),
            }
        except Exception as e:
            return {"error": str(e)}
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """获取当前价格"""
        info = self.get_stock_info(symbol)
        if info and "error" not in info:
            return info.get("price")
        return None
    
    def buy(self, symbol: str, price: float, quantity: int, 
            order_time: str = None, comment: str = "") -> dict:
        """
        买入股票
        
        Args:
            symbol: 股票代码
            price: 买入价格
            quantity: 买入数量（股）
            order_time: 下单时间（默认当前时间）
            comment: 备注
        
        Returns:
            交易结果
        """
        if quantity % self.LOT_SIZE != 0:
            return {"success": False, "error": f"买入数量必须是{self.LOT_SIZE}的整数倍"}
        
        if order_time is None:
            order_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 计算总成本
        trade_amount = price * quantity
        commission = self._calculate_commission(trade_amount)
        total_cost = trade_amount + commission
        
        # 检查资金
        if total_cost > self.cash:
            return {
                "success": False, 
                "error": f"资金不足，需要{total_cost:.2f}元，可用{self.cash:.2f}元"
            }
        
        # 执行买入
        self.cash -= total_cost
        
        # 更新持仓
        if symbol not in self.positions:
            self.positions[symbol] = {
                "quantity": 0,
                "avg_price": 0,
                "total_cost": 0
            }
        
        pos = self.positions[symbol]
        old_qty = pos["quantity"]
        old_cost = pos["avg_price"] * old_qty
        
        new_qty = old_qty + quantity
        new_cost = old_cost + trade_amount + commission
        pos["quantity"] = new_qty
        pos["avg_price"] = new_cost / new_qty if new_qty > 0 else 0
        pos["total_cost"] = new_cost
        
        # 记录交易
        trade_record = {
            "time": order_time,
            "symbol": symbol,
            "type": "buy",
            "price": price,
            "quantity": quantity,
            "amount": trade_amount,
            "commission": commission,
            "total": total_cost,
            "comment": comment
        }
        self.trades.append(trade_record)
        
        self._save_state()
        
        return {
            "success": True,
            "symbol": symbol,
            "type": "buy",
            "price": price,
            "quantity": quantity,
            "total_cost": total_cost,
            "cash_remaining": self.cash
        }
    
    def sell(self, symbol: str, price: float, quantity: int,
             order_time: str = None, comment: str = "") -> dict:
        """
        卖出股票
        
        Args:
            symbol: 股票代码
            price: 卖出价格
            quantity: 卖出数量（股）
            order_time: 下单时间
            comment: 备注
        
        Returns:
            交易结果
        """
        if quantity % self.LOT_SIZE != 0:
            return {"success": False, "error": f"卖出数量必须是{self.LOT_SIZE}的整数倍"}
        
        if order_time is None:
            order_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 检查持仓
        if symbol not in self.positions:
            return {"success": False, "error": f"没有{symbol}的持仓"}
        
        pos = self.positions[symbol]
        if pos["quantity"] < quantity:
            return {
                "success": False,
                "error": f"持仓不足，持有{pos['quantity']}股，想卖{quantity}股"
            }
        
        # 计算收入
        trade_amount = price * quantity
        commission = self._calculate_commission(trade_amount)
        stamp_duty = self._calculate_stamp_duty(trade_amount)
        total_received = trade_amount - commission - stamp_duty
        
        # 计算盈亏
        cost_basis = pos["avg_price"] * quantity
        profit = trade_amount - cost_basis - commission - stamp_duty
        
        # 执行卖出
        self.cash += total_received
        pos["quantity"] -= quantity
        
        # 如果清仓，删除持仓记录
        if pos["quantity"] == 0:
            del self.positions[symbol]
        
        # 记录交易
        trade_record = {
            "time": order_time,
            "symbol": symbol,
            "type": "sell",
            "price": price,
            "quantity": quantity,
            "amount": trade_amount,
            "commission": commission,
            "stamp_duty": stamp_duty,
            "total": total_received,
            "profit": profit,
            "comment": comment
        }
        self.trades.append(trade_record)
        
        self._save_state()
        
        return {
            "success": True,
            "symbol": symbol,
            "type": "sell",
            "price": price,
            "quantity": quantity,
            "total_received": total_received,
            "profit": profit,
            "cash_remaining": self.cash
        }
    
    def get_positions(self) -> List[dict]:
        """获取当前持仓列表"""
        result = []
        for symbol, pos in self.positions.items():
            info = self.get_stock_info(symbol)
            current_price = info.get("price", 0) if info else 0
            
            market_value = current_price * pos["quantity"]
            cost_basis = pos["total_cost"]
            profit = market_value - cost_basis
            profit_pct = (profit / cost_basis * 100) if cost_basis > 0 else 0
            
            result.append({
                "symbol": symbol,
                "name": info.get("name", "N/A") if info else "N/A",
                "quantity": pos["quantity"],
                "avg_price": pos["avg_price"],
                "current_price": current_price,
                "market_value": market_value,
                "cost_basis": cost_basis,
                "profit": profit,
                "profit_pct": profit_pct
            })
        return result
    
    def get_portfolio_summary(self) -> dict:
        """获取投资组合总览"""
        positions = self.get_positions()
        total_market_value = sum(p["market_value"] for p in positions)
        total_cost = sum(p["cost_basis"] for p in positions)
        total_profit = total_market_value - total_cost
        
        total_assets = self.cash + total_market_value
        total_return = total_assets - self.initial_capital
        total_return_pct = (total_return / self.initial_capital * 100) if self.initial_capital > 0 else 0
        
        return {
            "initial_capital": self.initial_capital,
            "cash": self.cash,
            "market_value": total_market_value,
            "total_assets": total_assets,
            "total_profit": total_profit,
            "total_return": total_return,
            "total_return_pct": round(total_return_pct, 2),
            "position_count": len(positions)
        }
    
    def get_trade_history(self, limit: int = 20) -> List[dict]:
        """获取交易记录"""
        return self.trades[-limit:]
    
    def reset(self, initial_capital: float = None):
        """重置交易器"""
        self.positions = {}
        self.trades = []
        self.cash = initial_capital or self.initial_capital
        self._save_state()
        return {"success": True, "message": "交易器已重置"}


# 便捷函数
def create_trader(initial_capital: float = 100000) -> AShareTrader:
    """创建交易器实例"""
    return AShareTrader(initial_capital=initial_capital)


if __name__ == "__main__":
    # 测试
    print("=== A 股模拟交易器测试 ===\n")
    
    trader = create_trader(100000)
    
    # 查看初始状态
    print("初始状态:")
    print(trader.get_portfolio_summary())
    print()
    
    # 测试买入
    print("测试买入 600519 (贵州茅台) 100 股 @ 1500 元:")
    result = trader.buy("600519", price=1500, quantity=100, comment="测试买入")
    print(result)
    print()
    
    # 查看持仓
    print("当前持仓:")
    for pos in trader.get_positions():
        print(pos)
    print()
    
    # 查看总资产
    print("总资产:")
    print(trader.get_portfolio_summary())
