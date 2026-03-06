# -*- coding: utf-8 -*-
"""
多账户管理系统
支持多个独立仓位同时运行
"""
import os
import json
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

from trader import AShareTrader
from config_strategy import load_config, StrategyConfig
from quant_analyzer import QuantAnalyzer
from data_source import get_data_source


@dataclass
class AccountConfig:
    """账户配置"""
    account_id: str
    name: str
    initial_capital: float
    positions: Dict[str, dict]  # {symbol: {quantity, avg_price}}
    cash: float
    description: str


class MultiAccountManager:
    """多账户管理器"""
    
    def __init__(self, base_dir: str = None):
        self.base_dir = base_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'accounts')
        os.makedirs(self.base_dir, exist_ok=True)
        
        self.accounts: Dict[str, AShareTrader] = {}
        self.configs: Dict[str, AccountConfig] = {}
        self._load_all_accounts()
    
    def _get_account_dir(self, account_id: str) -> str:
        """获取账户目录"""
        return os.path.join(self.base_dir, account_id)
    
    def _load_all_accounts(self):
        """加载所有账户"""
        if not os.path.exists(self.base_dir):
            return
        
        for account_id in os.listdir(self.base_dir):
            account_dir = os.path.join(self.base_dir, account_id)
            if os.path.isdir(account_dir):
                self._load_account(account_id)
    
    def _load_account(self, account_id: str) -> bool:
        """加载单个账户"""
        account_dir = self._get_account_dir(account_id)
        config_file = os.path.join(account_dir, 'account.json')
        
        if not os.path.exists(config_file):
            return False
        
        with open(config_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        config = AccountConfig(
            account_id=data['account_id'],
            name=data['name'],
            initial_capital=data['initial_capital'],
            positions=data.get('positions', {}),
            cash=data.get('cash', data['initial_capital']),
            description=data.get('description', '')
        )
        
        # 创建交易器
        trader = AShareTrader(initial_capital=config.initial_capital, data_dir=account_dir)
        
        # 恢复持仓
        if config.positions:
            trader.positions = config.positions
            trader.cash = config.cash
        
        self.accounts[account_id] = trader
        self.configs[account_id] = config
        
        return True
    
    def _save_account(self, account_id: str):
        """保存账户"""
        account_dir = self._get_account_dir(account_id)
        os.makedirs(account_dir, exist_ok=True)
        
        config = self.configs[account_id]
        trader = self.accounts[account_id]
        
        # 更新配置
        config.positions = trader.positions
        config.cash = trader.cash
        
        config_file = os.path.join(account_dir, 'account.json')
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(config), f, ensure_ascii=False, indent=2)
    
    def create_account(self, account_id: str, name: str, initial_capital: float,
                       positions: Dict = None, cash: float = None,
                       description: str = "") -> AShareTrader:
        """
        创建账户
        
        Args:
            account_id: 账户ID
            name: 账户名称
            initial_capital: 初始资金
            positions: 初始持仓 {symbol: {quantity, avg_price}}
            cash: 初始现金（默认等于初始资金）
            description: 描述
        
        Returns:
            交易器实例
        """
        if account_id in self.accounts:
            print(f"账户 {account_id} 已存在")
            return self.accounts[account_id]
        
        account_dir = self._get_account_dir(account_id)
        os.makedirs(account_dir, exist_ok=True)
        
        # 创建配置
        config = AccountConfig(
            account_id=account_id,
            name=name,
            initial_capital=initial_capital,
            positions=positions or {},
            cash=cash if cash is not None else initial_capital,
            description=description
        )
        self.configs[account_id] = config
        
        # 创建交易器
        trader = AShareTrader(initial_capital=initial_capital, data_dir=account_dir)
        
        # 设置初始持仓
        if positions:
            trader.positions = positions.copy()
            trader.cash = config.cash
        
        self.accounts[account_id] = trader
        self._save_account(account_id)
        
        print(f"创建账户: {name} ({account_id})")
        print(f"  初始资金: {initial_capital:,.0f} 元")
        if positions:
            print(f"  初始持仓: {len(positions)} 只")
        print(f"  可用现金: {config.cash:,.0f} 元")
        
        return trader
    
    def get_account(self, account_id: str) -> Optional[AShareTrader]:
        """获取账户"""
        return self.accounts.get(account_id)
    
    def get_account_summary(self, account_id: str) -> Dict:
        """获取账户概览"""
        if account_id not in self.accounts:
            return {}
        
        trader = self.accounts[account_id]
        config = self.configs[account_id]
        summary = trader.get_portfolio_summary()
        
        return {
            'account_id': account_id,
            'name': config.name,
            'initial_capital': config.initial_capital,
            'cash': summary['cash'],
            'market_value': summary['market_value'],
            'total_assets': summary['total_assets'],
            'total_return': summary['total_return'],
            'total_return_pct': summary['total_return_pct'],
            'position_count': summary['position_count'],
            'positions': trader.get_positions()
        }
    
    def list_accounts(self) -> List[Dict]:
        """列出所有账户"""
        return [self.get_account_summary(aid) for aid in self.accounts.keys()]
    
    def run_strategy(self, account_id: str, session: str = None) -> Dict:
        """
        对单个账户运行策略
        
        Args:
            account_id: 账户ID
            session: 交易时段
        
        Returns:
            交易结果
        """
        if account_id not in self.accounts:
            return {'error': f'账户 {account_id} 不存在'}
        
        trader = self.accounts[account_id]
        config = load_config("balanced")
        analyzer = QuantAnalyzer(config)
        
        # 获取股票池（当前持仓 + Top股票）
        positions = trader.get_positions()
        symbols = list(set([p['symbol'] for p in positions] + list(config.stock_pool)))
        
        results = []
        
        # 分析并交易
        for symbol in symbols[:10]:  # 限制分析数量
            result = analyzer.analyze_stock(symbol)
            
            if result.signal == 'buy' and result.confidence >= 0.65:
                # 买入逻辑
                if result.price > 0:
                    summary = trader.get_portfolio_summary()
                    buy_amount = summary['cash'] * config.risk_params.max_position_pct
                    quantity = int(buy_amount / result.price / 100) * 100
                    
                    if quantity >= 100:
                        trade_result = trader.buy(symbol, result.price, quantity,
                                                comment=f"{session or 'auto'}买入")
                        if trade_result.get('success'):
                            results.append({
                                'symbol': symbol,
                                'action': 'buy',
                                'quantity': quantity,
                                'price': result.price,
                                'score': result.total_score
                            })
            
            elif result.signal == 'sell' and result.confidence >= 0.60:
                # 卖出逻辑
                pos = next((p for p in positions if p['symbol'] == symbol), None)
                if pos and pos['quantity'] > 0:
                    trade_result = trader.sell(symbol, result.price, pos['quantity'],
                                              comment=f"{session or 'auto'}卖出")
                    if trade_result.get('success'):
                        results.append({
                            'symbol': symbol,
                            'action': 'sell',
                            'quantity': pos['quantity'],
                            'price': result.price,
                            'profit': trade_result.get('profit', 0)
                        })
        
        # 保存账户状态
        self._save_account(account_id)
        
        return {
            'account_id': account_id,
            'session': session,
            'trades': results,
            'summary': self.get_account_summary(account_id)
        }
    
    def run_all_accounts(self, session: str = None) -> List[Dict]:
        """对所有账户运行策略"""
        results = []
        for account_id in self.accounts.keys():
            result = self.run_strategy(account_id, session)
            results.append(result)
        return results


def init_three_accounts():
    """初始化三个仓位"""
    manager = MultiAccountManager()
    
    # 仓位1: 当前预设持股
    manager.create_account(
        account_id="portfolio_1",
        name="仓位1-预设持股",
        initial_capital=10531,  # 5236+2945+1350+1000
        positions={
            "002230": {"quantity": 100, "avg_price": 52.36, "total_cost": 5241},
            "600009": {"quantity": 100, "avg_price": 29.45, "total_cost": 2950}
        },
        cash=1000,
        description="预设持仓：科大讯飞100股+上海机场100股"
    )
    
    # 仓位2: 20万初始资金
    manager.create_account(
        account_id="portfolio_2",
        name="仓位2-20万资金",
        initial_capital=200000,
        positions={},
        cash=200000,
        description="20万初始资金，空仓起步"
    )
    
    # 仓位3: 200万初始资金
    manager.create_account(
        account_id="portfolio_3",
        name="仓位3-200万资金",
        initial_capital=2000000,
        positions={},
        cash=2000000,
        description="200万初始资金，空仓起步"
    )
    
    return manager


def show_all_accounts(manager: MultiAccountManager = None):
    """显示所有账户状态"""
    if manager is None:
        manager = MultiAccountManager()
    
    print("\n" + "="*80)
    print("账户总览")
    print("="*80)
    
    for summary in manager.list_accounts():
        print(f"\n【{summary['name']}】({summary['account_id']})")
        print(f"  初始资金: {summary['initial_capital']:>12,.0f} 元")
        print(f"  可用现金: {summary['cash']:>12,.0f} 元")
        print(f"  持仓市值: {summary['market_value']:>12,.0f} 元")
        print(f"  总资产:   {summary['total_assets']:>12,.0f} 元")
        print(f"  总盈亏:   {summary['total_return']:>12,.0f} 元 ({summary['total_return_pct']:+.2f}%)")
        print(f"  持仓数量: {summary['position_count']} 只")
        
        if summary['positions']:
            print("  持仓明细:")
            for pos in summary['positions']:
                print(f"    {pos['symbol']}: {pos['quantity']}股 @ {pos['avg_price']:.2f}元")
    
    print("\n" + "="*80)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "init":
        # 初始化三个仓位
        manager = init_three_accounts()
        show_all_accounts(manager)
    elif len(sys.argv) > 1 and sys.argv[1] == "show":
        # 显示账户状态
        show_all_accounts()
    elif len(sys.argv) > 1 and sys.argv[1] == "run":
        # 运行策略
        manager = MultiAccountManager()
        session = sys.argv[2] if len(sys.argv) > 2 else None
        results = manager.run_all_accounts(session)
        for r in results:
            print(f"\n{r.get('account_id')}: {len(r.get('trades', []))} 笔交易")
        show_all_accounts(manager)
    else:
        # 默认显示状态
        show_all_accounts()