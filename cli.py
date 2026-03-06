"""
A 股模拟交易器 - 命令行交互界面
"""
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trader import AShareTrader, create_trader


def print_menu():
    """打印菜单"""
    print("\n" + "="*50)
    print("🐕 A 股模拟交易器 - 福贵版 👑")
    print("="*50)
    print("1. 查询股票信息  [info <代码>]")
    print("2. 买入股票      [buy <代码> <价格> <数量>]")
    print("3. 卖出股票      [sell <代码> <价格> <数量>]")
    print("4. 查看持仓      [positions]")
    print("5. 查看总资产    [summary]")
    print("6. 查看交易记录  [history]")
    print("7. 重置账户      [reset]")
    print("8. 退出          [quit/exit]")
    print("="*50)


def parse_command(cmd_str: str):
    """解析命令"""
    parts = cmd_str.strip().split()
    if not parts:
        return None, []
    return parts[0].lower(), parts[1:]


def main():
    """主函数"""
    # 初始化交易器
    trader = create_trader(10000)
    print("交易器已初始化，初始资金：10,000 元")
    
    while True:
        print_menu()
        
        try:
            cmd_str = input("\n请输入命令 > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见，老板！")
            break
        
        if not cmd_str:
            continue
        
        cmd, args = parse_command(cmd_str)
        
        # 处理命令
        if cmd in ["quit", "exit", "q"]:
            print("👋 再见，老板！")
            break
        
        elif cmd == "info":
            if len(args) < 1:
                print("❌ 用法：info <股票代码>")
                continue
            symbol = args[0]
            info = trader.get_stock_info(symbol)
            if info and "error" not in info:
                print(f"\n📊 {info.get('name', 'N/A')} ({symbol})")
                print(f"   当前价：¥{info.get('price', 0):.2f}")
                print(f"   涨跌幅：{info.get('change_pct', 0):.2f}%")
                print(f"   今开：¥{info.get('open', 0):.2f}")
                print(f"   最高：¥{info.get('high', 0):.2f}")
                print(f"   最低：¥{info.get('low', 0):.2f}")
                print(f"   昨收：¥{info.get('prev_close', 0):.2f}")
            else:
                print(f"❌ {info.get('error', '查询失败')}")
        
        elif cmd == "buy":
            if len(args) < 3:
                print("❌ 用法：buy <股票代码> <价格> <数量>")
                print("   例：buy 600519 1500 100")
                continue
            symbol = args[0]
            try:
                price = float(args[1])
                quantity = int(args[2])
            except ValueError:
                print("❌ 价格和数量必须是数字")
                continue
            
            comment = " ".join(args[3:]) if len(args) > 3 else ""
            result = trader.buy(symbol, price, quantity, comment=comment)
            
            if result.get("success"):
                print(f"✅ 买入成功!")
                print(f"   {symbol} x {quantity}股 @ ¥{price:.2f}")
                print(f"   总成本：¥{result.get('total_cost', 0):.2f}")
                print(f"   剩余资金：¥{result.get('cash_remaining', 0):.2f}")
            else:
                print(f"❌ 买入失败：{result.get('error', '未知错误')}")
        
        elif cmd == "sell":
            if len(args) < 3:
                print("❌ 用法：sell <股票代码> <价格> <数量>")
                print("   例：sell 600519 1550 50")
                continue
            symbol = args[0]
            try:
                price = float(args[1])
                quantity = int(args[2])
            except ValueError:
                print("❌ 价格和数量必须是数字")
                continue
            
            comment = " ".join(args[3:]) if len(args) > 3 else ""
            result = trader.sell(symbol, price, quantity, comment=comment)
            
            if result.get("success"):
                print(f"✅ 卖出成功!")
                print(f"   {symbol} x {quantity}股 @ ¥{price:.2f}")
                print(f"   收入：¥{result.get('total_received', 0):.2f}")
                print(f"   盈亏：¥{result.get('profit', 0):.2f}")
                print(f"   剩余资金：¥{result.get('cash_remaining', 0):.2f}")
            else:
                print(f"❌ 卖出失败：{result.get('error', '未知错误')}")
        
        elif cmd == "positions":
            positions = trader.get_positions()
            if not positions:
                print("\n📭 暂无持仓")
            else:
                print("\n📊 当前持仓:")
                print("-"*80)
                print(f"{'代码':<8} {'名称':<10} {'数量':>8} {'成本价':>10} {'现价':>10} {'市值':>12} {'盈亏':>12} {'盈亏%':>8}")
                print("-"*80)
                for pos in positions:
                    profit_str = f"¥{pos['profit']:>10.2f}"
                    profit_pct_str = f"{pos['profit_pct']:>7.2f}%"
                    print(f"{pos['symbol']:<8} {pos['name']:<10} {pos['quantity']:>8} "
                          f"¥{pos['avg_price']:>9.2f} ¥{pos['current_price']:>9.2f} "
                          f"¥{pos['market_value']:>11.2f} {profit_str} {profit_pct_str}")
                print("-"*80)
        
        elif cmd == "summary":
            summary = trader.get_portfolio_summary()
            print("\n📊 资产总览:")
            print("-"*40)
            print(f"   初始资金：   ¥{summary['initial_capital']:>12,.2f}")
            print(f"   可用现金：   ¥{summary['cash']:>12,.2f}")
            print(f"   持仓市值：   ¥{summary['market_value']:>12,.2f}")
            print(f"   ─────────────────")
            print(f"   总资产：     ¥{summary['total_assets']:>12,.2f}")
            print(f"   总盈亏：     ¥{summary['total_return']:>12,.2f} ({summary['total_return_pct']:>+.2f}%)")
            print(f"   持仓数量：   {summary['position_count']} 只")
            print("-"*40)
        
        elif cmd == "history":
            trades = trader.get_trade_history(20)
            if not trades:
                print("\n📭 暂无交易记录")
            else:
                print("\n📜 交易记录 (最近 20 条):")
                print("-"*90)
                print(f"{'时间':<20} {'代码':<8} {'类型':>6} {'价格':>10} {'数量':>8} {'金额':>12} {'盈亏':>12}")
                print("-"*90)
                for t in trades:
                    time_str = t.get('time', '')[:19]
                    type_str = "买入" if t.get('type') == 'buy' else "卖出"
                    profit_str = f"¥{t.get('profit', 0):>11.2f}" if t.get('type') == 'sell' else "-"
                    print(f"{time_str:<20} {t.get('symbol', ''):<8} {type_str:>6} "
                          f"¥{t.get('price', 0):>9.2f} {t.get('quantity', 0):>8} "
                          f"¥{t.get('amount', 0):>11.2f} {profit_str}")
                print("-"*90)
        
        elif cmd == "reset":
            confirm = input("⚠️ 确定要重置账户吗？所有持仓和记录将被清空！(y/n): ")
            if confirm.lower() == 'y':
                trader.reset()
                print("✅ 账户已重置")
            else:
                print("❌ 已取消")
        
        else:
            print(f"❌ 未知命令：{cmd}")
            print("   输入命令或简写，如：info 600519  或  buy 600519 1500 100")


if __name__ == "__main__":
    main()
