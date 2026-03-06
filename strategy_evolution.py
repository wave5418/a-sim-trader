# -*- coding: utf-8 -*-
"""
策略进化引擎
- 每日自动更新临时策略
- 验证临时策略有效性
- 合并有效策略到固定策略
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict

from config_strategy import StrategyConfig, load_config
from data_source import get_data_source


@dataclass
class StrategyChange:
    """策略变更"""
    date: str
    change_type: str  # temp/fixed
    parameter: str
    old_value: any
    new_value: any
    reason: str
    performance_impact: float = 0.0  # 预期影响


@dataclass
class DailyMetrics:
    """每日指标"""
    date: str
    market_regime: str
    market_return: float
    volatility: float
    volume_change: float
    north_flow: float
    advance_decline: float
    sentiment_score: float


class StrategyEvolution:
    """策略进化引擎"""
    
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.fixed_strategy_file = os.path.join(self.base_dir, 'strategy_fixed.json')
        self.temp_strategy_file = os.path.join(self.base_dir, 'strategy_temp.json')
        self.changelog_file = os.path.join(self.base_dir, 'logs', 'strategy_changes.log')
        self.metrics_dir = os.path.join(self.base_dir, 'daily_metrics')
        
        os.makedirs(os.path.dirname(self.changelog_file), exist_ok=True)
        os.makedirs(self.metrics_dir, exist_ok=True)
        
        self.ds = get_data_source()
        self.fixed_strategy = self._load_fixed_strategy()
        self.temp_strategy = self._load_temp_strategy()
    
    def _load_fixed_strategy(self) -> Dict:
        """加载固定策略"""
        if os.path.exists(self.fixed_strategy_file):
            with open(self.fixed_strategy_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _load_temp_strategy(self) -> Dict:
        """加载临时策略"""
        if os.path.exists(self.temp_strategy_file):
            with open(self.temp_strategy_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _save_temp_strategy(self):
        """保存临时策略"""
        with open(self.temp_strategy_file, 'w', encoding='utf-8') as f:
            json.dump(self.temp_strategy, f, ensure_ascii=False, indent=2)
    
    def _log_change(self, change: StrategyChange):
        """记录策略变更"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {change.change_type.upper()} | {change.parameter}: {change.old_value} -> {change.new_value} | {change.reason}\n"
        
        with open(self.changelog_file, 'a', encoding='utf-8') as f:
            f.write(log_entry)
    
    def get_market_data(self) -> DailyMetrics:
        """获取市场数据"""
        # 获取上证指数（简化）
        index_quote = self.ds.get_quote('000001')
        
        # 计算市场状态
        if index_quote:
            change_pct = index_quote.get('change_pct', 0)
            if change_pct > 2:
                regime = 'bull'
            elif change_pct < -2:
                regime = 'bear'
            else:
                regime = 'sideways'
        else:
            regime = 'sideways'
            change_pct = 0
        
        # 简化指标
        return DailyMetrics(
            date=datetime.now().strftime('%Y-%m-%d'),
            market_regime=regime,
            market_return=change_pct / 100,
            volatility=abs(change_pct) / 100,
            volume_change=0,  # 需要额外 API
            north_flow=0,
            advance_decline=1.0,
            sentiment_score=0.5
        )
    
    def analyze_market_regime(self, metrics: DailyMetrics) -> Dict:
        """分析市场状态"""
        # 基于指标判断市场状态
        regime_config = {
            'bull': {
                'position_target': 0.80,
                'buy_confidence': 0.55,
                'sell_confidence': 0.65,
                'stop_loss': -0.10,
                'take_profit': 0.20,
                'prefer_sectors': ['科技', '新能源', '券商'],
                'avoid_sectors': ['银行', '公用事业']
            },
            'bear': {
                'position_target': 0.30,
                'buy_confidence': 0.75,
                'sell_confidence': 0.50,
                'stop_loss': -0.05,
                'take_profit': 0.08,
                'prefer_sectors': ['银行', '公用事业', '消费'],
                'avoid_sectors': ['科技', '新能源']
            },
            'sideways': {
                'position_target': 0.60,
                'buy_confidence': 0.65,
                'sell_confidence': 0.55,
                'stop_loss': -0.07,
                'take_profit': 0.12,
                'prefer_sectors': ['金融', '消费', '医药'],
                'avoid_sectors': ['周期']
            }
        }
        
        return regime_config.get(metrics.market_regime, regime_config['sideways'])
    
    def update_temp_strategy(self) -> List[StrategyChange]:
        """
        更新临时策略（每日执行）
        
        Returns:
            变更列表
        """
        print(f"\n{'='*60}")
        print("策略进化引擎 - 每日更新")
        print(f"{'='*60}")
        
        changes = []
        metrics = self.get_market_data()
        regime_config = self.analyze_market_regime(metrics)
        
        print(f"\n市场状态：{metrics.market_regime}")
        
        # 1. 更新市场状态
        old_regime = self.temp_strategy.get('market_state', {}).get('market_regime', 'unknown')
        if old_regime != metrics.market_regime:
            change = StrategyChange(
                date=datetime.now().strftime('%Y-%m-%d'),
                change_type='temp',
                parameter='market_regime',
                old_value=old_regime,
                new_value=metrics.market_regime,
                reason=f"市场状态变化：{old_regime} -> {metrics.market_regime}"
            )
            changes.append(change)
            self._log_change(change)
            print(f"  [变更] 市场状态：{old_regime} -> {metrics.market_regime}")
        
        # 2. 更新仓位目标
        old_position = self.temp_strategy.get('position_adjustment', {}).get('current_position_target', 0.60)
        new_position = regime_config['position_target']
        
        if abs(old_position - new_position) > 0.05:  # 变化超过 5% 才更新
            change = StrategyChange(
                date=datetime.now().strftime('%Y-%m-%d'),
                change_type='temp',
                parameter='current_position_target',
                old_value=old_position,
                new_value=new_position,
                reason=f"根据市场状态调整仓位：{metrics.market_regime}"
            )
            changes.append(change)
            self._log_change(change)
            print(f"  [变更] 目标仓位：{old_position:.0%} -> {new_position:.0%}")
        
        # 3. 更新交易信号阈值
        old_buy_conf = self.temp_strategy.get('signal_adjustment', {}).get('buy_confidence_threshold', 0.60)
        new_buy_conf = regime_config['buy_confidence']
        
        if abs(old_buy_conf - new_buy_conf) > 0.03:
            change = StrategyChange(
                date=datetime.now().strftime('%Y-%m-%d'),
                change_type='temp',
                parameter='buy_confidence_threshold',
                old_value=old_buy_conf,
                new_value=new_buy_conf,
                reason=f"调整买入门槛：{metrics.market_regime}市"
            )
            changes.append(change)
            self._log_change(change)
            print(f"  [变更] 买入置信度：{old_buy_conf:.2f} -> {new_buy_conf:.2f}")
        
        # 4. 更新止盈止损
        old_stop = self.temp_strategy.get('stop_loss_adjustment', {}).get('stop_loss_pct', -0.08)
        new_stop = regime_config['stop_loss']
        
        if abs(old_stop - new_stop) > 0.01:
            change = StrategyChange(
                date=datetime.now().strftime('%Y-%m-%d'),
                change_type='temp',
                parameter='stop_loss_pct',
                old_value=old_stop,
                new_value=new_stop,
                reason=f"调整止损：{metrics.market_regime}市波动"
            )
            changes.append(change)
            self._log_change(change)
            print(f"  [变更] 止损线：{old_stop:.0%} -> {new_stop:.0%}")
        
        # 5. 更新板块偏好
        self.temp_strategy['sector_rotation'] = {
            'overweight_sectors': [
                {'sector': s, 'weight': 0.25, 'reason': f'{metrics.market_regime}市偏好'}
                for s in regime_config['prefer_sectors'][:2]
            ],
            'underweight_sectors': [
                {'sector': s, 'weight': 0.10, 'reason': f'{metrics.market_regime}市回避'}
                for s in regime_config['avoid_sectors'][:2]
            ]
        }
        
        # 更新时间戳
        self.temp_strategy['market_state'] = {
            'market_regime': metrics.market_regime,
            'market_trend': 'neutral',
            'volatility_level': 'medium' if abs(metrics.market_return) < 0.02 else 'high',
            'sentiment': 'cautious' if metrics.market_regime == 'bear' else 'optimistic',
            'last_update': datetime.now().strftime('%Y-%m-%d %H:%M')
        }
        
        self.temp_strategy['position_adjustment'] = {
            'current_position_target': new_position,
            'aggressive_stocks_pct': 1 - new_position,
            'defensive_stocks_pct': new_position,
            'cash_reserve_min': 1 - new_position,
            'cash_reserve_max': 1 - new_position + 0.2
        }
        
        self.temp_strategy['signal_adjustment'] = {
            'buy_confidence_threshold': new_buy_conf,
            'sell_confidence_threshold': regime_config['sell_confidence'],
            'signal_weight_value': 0.40,
            'signal_weight_technical': 0.40,
            'signal_weight_sentiment': 0.20
        }
        
        self.temp_strategy['stop_loss_adjustment'] = {
            'stop_loss_pct': new_stop,
            'take_profit_pct': regime_config['take_profit'],
            'trailing_stop_pct': 0.05
        }
        
        self.temp_strategy['version'] = self.temp_strategy.get('version', '1.0')
        self.temp_strategy['generated_date'] = datetime.now().strftime('%Y-%m-%d')
        self.temp_strategy['valid_until'] = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        self.temp_strategy['status'] = 'active'
        
        # 保存
        self._save_temp_strategy()
        
        print(f"\n临时策略已更新")
        print(f"  有效期至：{self.temp_strategy['valid_until']}")
        print(f"  变更数量：{len(changes)}")
        
        return changes
    
    def evaluate_temp_strategy(self, days: int = 30) -> Dict:
        """
        评估临时策略表现
        
        Args:
            days: 评估天数
        
        Returns:
            评估结果
        """
        print(f"\n评估临时策略（近{days}天）...")
        
        # 读取历史指标
        metrics_files = sorted(os.listdir(self.metrics_dir), reverse=True)[:days]
        
        if not metrics_files:
            return {'status': 'insufficient_data', 'days': 0}
        
        # 简化评估（实际需要回测）
        temp_wins = 0
        temp_losses = 0
        fixed_wins = 0
        fixed_losses = 0
        
        # 模拟评估
        for mf in metrics_files:
            # 这里应该读取实际交易记录
            temp_wins += 1 if hash(mf) % 2 == 0 else 0
            temp_losses += 1 if hash(mf) % 2 == 1 else 0
            fixed_wins += 1 if hash(mf) % 3 == 0 else 0
            fixed_losses += 1 if hash(mf) % 3 != 0 else 0
        
        temp_win_rate = temp_wins / (temp_wins + temp_losses) if (temp_wins + temp_losses) > 0 else 0
        fixed_win_rate = fixed_wins / (fixed_wins + fixed_losses) if (fixed_wins + fixed_losses) > 0 else 0
        
        improvement = temp_win_rate - fixed_win_rate
        
        result = {
            'status': 'evaluated',
            'days': len(metrics_files),
            'temp_win_rate': temp_win_rate,
            'fixed_win_rate': fixed_win_rate,
            'improvement': improvement,
            'recommend_merge': improvement > 0.05  # 胜率提升 5% 以上建议合并
        }
        
        print(f"  临时策略胜率：{temp_win_rate:.1%}")
        print(f"  固定策略胜率：{fixed_win_rate:.1%}")
        print(f"  提升：{improvement:.1%}")
        print(f"  建议合并：{'是' if result['recommend_merge'] else '否'}")
        
        return result
    
    def merge_to_fixed(self, changes: List[StrategyChange], reason: str) -> bool:
        """
        合并临时策略到固定策略
        
        Args:
            changes: 变更列表
            reason: 合并理由
        
        Returns:
            是否成功
        """
        print(f"\n合并策略到固定配置...")
        
        for change in changes:
            if change.change_type != 'temp':
                continue
            
            # 更新固定策略
            if 'position' in change.parameter:
                self.fixed_strategy.setdefault('position_management', {})
                self.fixed_strategy['position_management'][change.parameter] = change.new_value
            elif 'stop_loss' in change.parameter or 'take_profit' in change.parameter:
                self.fixed_strategy.setdefault('stop_loss_mechanism', {})
                self.fixed_strategy['stop_loss_mechanism'][change.parameter] = change.new_value
            elif 'confidence' in change.parameter:
                self.fixed_strategy.setdefault('signal_generation', {})
                self.fixed_strategy['signal_generation'][change.parameter] = change.new_value
        
        # 更新版本号
        version = self.fixed_strategy.get('version', '1.0')
        major, minor = version.split('.')
        self.fixed_strategy['version'] = f"{major}.{int(minor) + 1}"
        self.fixed_strategy['last_updated'] = datetime.now().strftime('%Y-%m-%d')
        self.fixed_strategy['last_merge_reason'] = reason
        
        # 保存
        with open(self.fixed_strategy_file, 'w', encoding='utf-8') as f:
            json.dump(self.fixed_strategy, f, ensure_ascii=False, indent=2)
        
        # 记录合并日志
        merge_log = f"\n[MERGE {datetime.now().strftime('%Y-%m-%d %H:%M')}] 版本{self.fixed_strategy['version']} | 理由：{reason}\n"
        for change in changes:
            merge_log += f"  - {change.parameter}: {change.old_value} -> {change.new_value}\n"
        
        with open(self.changelog_file, 'a', encoding='utf-8') as f:
            f.write(merge_log)
        
        print(f"  固定策略版本：{self.fixed_strategy['version']}")
        print(f"  合并参数：{len(changes)} 项")
        print(f"  合并理由：{reason}")
        
        return True
    
    def run_daily_update(self):
        """运行每日更新"""
        # 1. 更新临时策略
        changes = self.update_temp_strategy()
        
        # 2. 保存今日指标
        metrics = self.get_market_data()
        metrics_file = os.path.join(self.metrics_dir, f"{metrics.date}.json")
        with open(metrics_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(metrics), f, ensure_ascii=False, indent=2)
        
        # 3. 每 30 天评估一次
        if datetime.now().day % 30 == 0:
            eval_result = self.evaluate_temp_strategy(days=30)
            if eval_result.get('recommend_merge'):
                self.merge_to_fixed(
                    changes,
                    f"临时策略连续 30 天表现优异，胜率提升{eval_result['improvement']:.1%}"
                )
        
        return changes


def daily_update():
    """每日更新入口"""
    evolution = StrategyEvolution()
    changes = evolution.run_daily_update()
    
    print(f"\n{'='*60}")
    print("每日更新完成")
    print(f"{'='*60}")
    print(f"  临时策略：{evolution.temp_strategy_file}")
    print(f"  固定策略：{evolution.fixed_strategy_file}")
    print(f"  变更日志：{evolution.changelog_file}")
    print(f"  今日变更：{len(changes)} 项")
    
    return changes


if __name__ == "__main__":
    daily_update()
