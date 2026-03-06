# -*- coding: utf-8 -*-
"""
A 股模拟交易器 - 定时交易提醒
每日三次：早盘 9:25、午盘 13:00、收盘 14:50
"""
import os
import sys
import json
from datetime import datetime, time
from typing import Optional, Dict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trader import AShareTrader

# 交易提醒时间
TRADING_TIMES = {
    'morning': '09:25',    # 早盘集合竞价后
    'afternoon': '13:00',  # 午盘开盘
    'close': '14:50'       # 收盘前 10 分钟
}

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trading_state.json')


class TradingScheduler:
    """交易调度器"""
    
    def __init__(self, trader: AShareTrader = None):
        self.trader = trader or AShareTrader()
        self.state = self._load_state()
    
    def _load_state(self) -> Dict:
        """加载状态"""
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'last_trades': {},  # {date: {session: timestamp}}
            'daily_summary': []
        }
    
    def _save_state(self):
        """保存状态"""
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)
    
    def _get_today(self) -> str:
        """获取今日日期字符串"""
        return datetime.now().strftime('%Y-%m-%d')
    
    def _is_trading_day(self) -> bool:
        """判断是否交易日（简单判断：工作日）"""
        today = datetime.now()
        return today.weekday() < 5  # 周一到周五
    
    def _can_trade(self, session: str) -> bool:
        """检查是否可以交易（每日每时段限一次）"""
        today = self._get_today()
        if today not in self.state['last_trades']:
            return True
        return session not in self.state['last_trades'][today]
    
    def _record_trade(self, session: str):
        """记录交易"""
        today = self._get_today()
        if today not in self.state['last_trades']:
            self.state['last_trades'][today] = {}
        self.state['last_trades'][today][session] = datetime.now().isoformat()
        self._save_state()
    
    def get_current_session(self) -> Optional[str]:
        """获取当前交易时段"""
        now = datetime.now().time()
        
        # 早盘 9:25-9:35
        morning_start = time(9, 25)
        morning_end = time(9, 35)
        
        # 午盘 13:00-13:10
        afternoon_start = time(13, 0)
        afternoon_end = time(13, 10)
        
        # 收盘 14:50-15:00
        close_start = time(14, 50)
        close_end = time(15, 0)
        
        if morning_start <= now <= morning_end:
            return 'morning'
        elif afternoon_start <= now <= afternoon_end:
            return 'afternoon'
        elif close_start <= now <= close_end:
            return 'close'
        
        return None
    
    def get_trading_reminder(self) -> Optional[Dict]:
        """
        获取交易提醒
        
        Returns:
            包含提醒信息的字典，非交易时段返回 None
        """
        if not self._is_trading_day():
            return None
        
        session = self.get_current_session()
        if not session:
            return None
        
        if not self._can_trade(session):
            return None
        
        # 获取持仓和市场数据
        positions = self.trader.get_positions()
        summary = self.trader.get_portfolio_summary()
        
        session_names = {
            'morning': '早盘',
            'afternoon': '午盘',
            'close': '收盘'
        }
        
        return {
            'session': session,
            'session_name': session_names[session],
            'time': datetime.now().strftime('%H:%M'),
            'summary': summary,
            'positions': positions,
            'message': self._generate_message(session, summary, positions)
        }
    
    def _generate_message(self, session: str, summary: Dict, positions: list) -> str:
        """生成提醒消息"""
        lines = []
        
        session_names = {
            'morning': '早盘',
            'afternoon': '午盘',
            'close': '收盘'
        }
        
        lines.append(f"【{session_names[session]}交易提醒】")
        lines.append(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append("")
        lines.append(f"总资产：{summary['total_assets']:,.2f} 元")
        lines.append(f"可用资金：{summary['cash']:,.2f} 元")
        lines.append(f"持仓市值：{summary['market_value']:,.2f} 元")
        lines.append(f"总盈亏：{summary['total_return']:,.2f} 元 ({summary['total_return_pct']:+.2f}%)")
        
        if positions:
            lines.append("")
            lines.append("持仓:")
            for pos in positions:
                profit_sign = '+' if pos['profit'] >= 0 else ''
                lines.append(f"  {pos['symbol']} {pos['name']}: {pos['quantity']}股 "
                           f"盈亏{profit_sign}{pos['profit']:,.2f}元 ({pos['profit_pct']:+.2f}%)")
        
        lines.append("")
        lines.append("可进行买入/卖出操作，或回复 skip 跳过今日该时段交易。")
        
        return '\n'.join(lines)
    
    def execute_trade(self, session: str, action: str, symbol: str = None, 
                     price: float = None, quantity: int = None, comment: str = "") -> Dict:
        """
        执行交易
        
        Args:
            session: 交易时段
            action: buy/sell
            symbol: 股票代码
            price: 价格
            quantity: 数量
            comment: 备注
        
        Returns:
            交易结果
        """
        if not self._can_trade(session):
            return {"success": False, "error": f"今日{session}时段已交易过"}
        
        if action == 'buy':
            result = self.trader.buy(symbol, price, quantity, comment=comment)
        elif action == 'sell':
            result = self.trader.sell(symbol, price, quantity, comment=comment)
        else:
            return {"success": False, "error": "未知操作"}
        
        if result.get('success'):
            self._record_trade(session)
        
        return result


def get_reminder() -> Optional[Dict]:
    """获取当前交易提醒（便捷函数）"""
    trader = AShareTrader()
    scheduler = TradingScheduler(trader)
    return scheduler.get_trading_reminder()


if __name__ == "__main__":
    # 测试
    reminder = get_reminder()
    
    if reminder:
        print(reminder['message'])
    else:
        print("当前非交易时段或非交易日")
        print("\n交易时段:")
        print("  早盘：09:25 - 09:35")
        print("  午盘：13:00 - 13:10")
        print("  收盘：14:50 - 15:00")
