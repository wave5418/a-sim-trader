# -*- coding: utf-8 -*-
"""
A 股量化策略配置
支持价值投资 + 技术面量化，参数可优化
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum


class StrategyType(Enum):
    """策略类型"""
    VALUE = "value"           # 价值投资
    GROWTH = "growth"         # 成长股
    MOMENTUM = "momentum"     # 动量策略
    MEAN_REVERSION = "mean_reversion"  # 均值回归
    BREAKOUT = "breakout"     # 突破策略


@dataclass
class ValueParams:
    """价值投资参数"""
    # 估值指标
    max_pe_ratio: float = 25.0        # 最大市盈率
    max_pb_ratio: float = 3.0         # 最大市净率
    min_roe: float = 0.08             # 最小 ROE 8%
    min_dividend_yield: float = 0.02  # 最小股息率 2%
    
    # 财务健康
    min_revenue_growth: float = 0.05   # 最小营收增长 5%
    min_profit_growth: float = 0.05    # 最小利润增长 5%
    max_debt_ratio: float = 0.6        # 最大资产负债率 60%
    
    # 权重
    pe_weight: float = 0.25
    pb_weight: float = 0.15
    roe_weight: float = 0.25
    dividend_weight: float = 0.15
    growth_weight: float = 0.20


@dataclass
class TechnicalParams:
    """技术分析参数"""
    # 均线
    ma_short: int = 5       # 短期均线
    ma_mid: int = 20        # 中期均线
    ma_long: int = 60       # 长期均线
    
    # MACD
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    
    # RSI
    rsi_period: int = 14
    rsi_oversold: float = 30   # 超卖线
    rsi_overbought: float = 70 # 超买线
    
    # 布林带
    bollinger_period: int = 20
    bollinger_std: float = 2.0
    
    # 成交量
    volume_ma_period: int = 20
    volume_spike_ratio: float = 2.0  # 放量倍数
    
    # 权重
    ma_weight: float = 0.25
    macd_weight: float = 0.25
    rsi_weight: float = 0.20
    bollinger_weight: float = 0.15
    volume_weight: float = 0.15


@dataclass
class RiskParams:
    """风险管理参数"""
    # 仓位控制
    max_position_pct: float = 0.40      # 单只股票最大仓位 40%
    min_position_pct: float = 0.10      # 单只股票最小仓位 10%
    max_total_position: int = 5         # 最大持仓数量
    
    # 止盈止损
    stop_loss_pct: float = -0.08        # 止损线 -8%
    take_profit_pct: float = 0.15       # 止盈线 +15%
    trailing_stop_pct: float = 0.05     # 移动止损 5%
    
    # 动态止损
    volatility_stop_loss: bool = True   # 波动率调整止损
    atr_period: int = 14
    atr_multiplier: float = 2.5         # ATR 倍数
    
    # 资金管理
    max_daily_trade: int = 3            # 每日最大交易次数
    max_drawdown_pct: float = -0.15     # 最大回撤 -15%
    
    # 交易成本
    commission_rate: float = 0.00025    # 佣金 0.025%
    stamp_duty_rate: float = 0.0005     # 印花税 0.05%
    min_commission: float = 5.0         # 最低佣金 5 元


@dataclass
class SignalParams:
    """信号生成参数"""
    # 买入信号
    buy_confidence_threshold: float = 0.65   # 买入置信度阈值
    buy_signal_min: int = 2                  # 最少买入信号数量
    
    # 卖出信号
    sell_confidence_threshold: float = 0.60  # 卖出置信度阈值
    
    # 信号权重
    value_signal_weight: float = 0.40        # 价值信号权重
    technical_signal_weight: float = 0.40    # 技术信号权重
    sentiment_signal_weight: float = 0.20    # 情绪信号权重
    
    # 时间窗口
    holding_period_min: int = 1              # 最小持有期 (天)
    holding_period_max: int = 60             # 最大持有期 (天)


@dataclass
class StrategyConfig:
    """策略总配置"""
    # 策略类型（可多选）
    active_strategies: List[StrategyType] = field(default_factory=lambda: [
        StrategyType.VALUE,
        StrategyType.MOMENTUM,
        StrategyType.MEAN_REVERSION
    ])
    
    # 参数组
    value_params: ValueParams = field(default_factory=ValueParams)
    technical_params: TechnicalParams = field(default_factory=TechnicalParams)
    risk_params: RiskParams = field(default_factory=RiskParams)
    signal_params: SignalParams = field(default_factory=SignalParams)
    
    # 股票池
    stock_pool: List[str] = field(default_factory=lambda: [
        "002230",  # 科大讯飞
        "600009",  # 上海机场
        "600028",  # 中国石化
        "600519",  # 贵州茅台
        "300750",  # 宁德时代
        "000858",  # 五粮液
        "601318",  # 中国平安
    ])
    
    # 回测配置
    backtest_days: int = 252          # 回测天数 (1 年交易日)
    initial_capital: float = 10000    # 初始资金
    
    # 日志
    log_level: str = "INFO"
    save_trades: bool = True


# 预设策略配置
PRESET_CONFIGS = {
    "conservative": {  # 保守型
        "active_strategies": [StrategyType.VALUE],
        "risk_params": {
            "max_position_pct": 0.25,
            "stop_loss_pct": -0.05,
            "take_profit_pct": 0.10,
        }
    },
    "balanced": {  # 平衡型 - 经 20 年回测优化
        "active_strategies": [StrategyType.VALUE, StrategyType.MOMENTUM],
        "risk_params": {
            "max_position_pct": 0.35,
            "stop_loss_pct": -0.08,
            "take_profit_pct": 0.15,
            "max_total_position": 10,
            "trailing_stop_pct": 0.05,
        },
        "signal_params": {
            "buy_confidence_threshold": 0.6,
            "sell_confidence_threshold": 0.6,
        }
    },
    "aggressive": {  # 激进型
        "active_strategies": [StrategyType.MOMENTUM, StrategyType.BREAKOUT],
        "risk_params": {
            "max_position_pct": 0.50,
            "stop_loss_pct": -0.12,
            "take_profit_pct": 0.25,
        }
    }
}


def load_config(preset: str = "balanced") -> StrategyConfig:
    """加载策略配置"""
    config = StrategyConfig()
    
    if preset in PRESET_CONFIGS:
        preset_data = PRESET_CONFIGS[preset]
        
        if "active_strategies" in preset_data:
            config.active_strategies = preset_data["active_strategies"]
        
        if "risk_params" in preset_data:
            for key, value in preset_data["risk_params"].items():
                setattr(config.risk_params, key, value)
    
    return config


def save_config(config: StrategyConfig, path: str):
    """保存配置到文件"""
    import json
    from dataclasses import asdict
    
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(asdict(config), f, ensure_ascii=False, indent=2)


def load_config_from_file(path: str) -> StrategyConfig:
    """从文件加载配置"""
    import json
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    config = StrategyConfig()
    
    # 还原枚举
    if "active_strategies" in data:
        config.active_strategies = [StrategyType(s) for s in data["active_strategies"]]
    
    # 还原嵌套 dataclass
    if "value_params" in data:
        config.value_params = ValueParams(**data["value_params"])
    if "technical_params" in data:
        config.technical_params = TechnicalParams(**data["technical_params"])
    if "risk_params" in data:
        config.risk_params = RiskParams(**data["risk_params"])
    if "signal_params" in data:
        config.signal_params = SignalParams(**data["signal_params"])
    
    return config


if __name__ == "__main__":
    # 测试配置
    config = load_config("balanced")
    
    print("策略配置 (平衡型):")
    print(f"  激活策略：{[s.value for s in config.active_strategies]}")
    print(f"  最大仓位：{config.risk_params.max_position_pct:.0%}")
    print(f"  止损线：{config.risk_params.stop_loss_pct:.1%}")
    print(f"  止盈线：{config.risk_params.take_profit_pct:.0%}")
    print(f"  股票池：{config.stock_pool}")
