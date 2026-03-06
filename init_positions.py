# -*- coding: utf-8 -*-
"""
初始化持仓 -  preset 预设配置
"""
import json
import os

DATA_DIR = os.path.dirname(os.path.abspath(__file__))

# 预设持仓配置
PRESETS = {
    "default": {
        "cash": 10000,
        "initial_capital": 10000,
        "positions": {}
    },
    "current": {
        "cash": 1000,
        "initial_capital": 10531,
        "positions": {
            "002230": {"quantity": 100, "avg_price": 52.36, "total_cost": 5241.00},
            "600009": {"quantity": 100, "avg_price": 29.45, "total_cost": 2950.00},
            "600028": {"quantity": 200, "avg_price": 6.75, "total_cost": 1355.00}
        }
    }
}


def init_positions(preset: str = "current"):
    """初始化持仓"""
    config = PRESETS.get(preset, PRESETS["default"])
    
    # 写入持仓
    positions_file = os.path.join(DATA_DIR, "positions.json")
    with open(positions_file, 'w', encoding='utf-8') as f:
        json.dump(config["positions"], f, ensure_ascii=False, indent=2)
    
    # 写入配置
    config_file = os.path.join(DATA_DIR, "config.json")
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump({
            "cash": config["cash"],
            "initial_capital": config["initial_capital"]
        }, f, ensure_ascii=False, indent=2)
    
    # 清空交易记录
    trades_file = os.path.join(DATA_DIR, "trades.json")
    with open(trades_file, 'w', encoding='utf-8') as f:
        json.dump([], f, ensure_ascii=False, indent=2)
    
    print(f"已初始化持仓配置：{preset}")
    print(f"  现金：{config['cash']} 元")
    print(f"  初始资金：{config['initial_capital']} 元")
    print(f"  持仓数量：{len(config['positions'])} 只")
    
    for code, pos in config["positions"].items():
        print(f"    {code}: {pos['quantity']} 股 @ {pos['avg_price']:.2f} 元")


if __name__ == "__main__":
    import sys
    preset = sys.argv[1] if len(sys.argv) > 1 else "current"
    init_positions(preset)
