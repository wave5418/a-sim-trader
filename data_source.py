# -*- coding: utf-8 -*-
"""
A 股数据源 - 腾讯财经 API
稳定、免费、无需注册

数据格式示例:
v_sh600519="1~贵州茅台~600519~1393.65~1399.04~1395.00~17254~..."
字段说明:
0: 未知
1: 名称
2: 代码
3: 当前价
4: 昨收
5: 今开
6: 成交量 (手)
7: 外盘
8: 内盘
9-20: 买卖盘口
32: 最高/最低/成交额
"""
import urllib.request
import re
from typing import Dict, List, Optional


class TencentStockData:
    """腾讯财经数据源"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': '*/*',
            'Referer': 'http://stockapp.finance.qq.com/',
        }
    
    def _fetch_url(self, url: str) -> str:
        """获取 URL 内容"""
        try:
            req = urllib.request.Request(url, headers=self.headers)
            with urllib.request.urlopen(req, timeout=15) as response:
                return response.read().decode('gbk', errors='ignore')
        except Exception as e:
            print(f"数据获取失败：{e}")
            return ""
    
    def _safe_float(self, value, default=0.0) -> float:
        """安全转换为浮点数"""
        if not value:
            return default
        try:
            # 处理 "1393.65/17254/2404380407" 这种格式，取第一个值
            if '/' in str(value):
                value = str(value).split('/')[0]
            return float(value)
        except (ValueError, TypeError):
            return default
    
    def _parse_quote(self, symbol: str, data: str) -> Optional[Dict]:
        """解析腾讯股票行情"""
        match = re.search(r'v_{}="([^"]+)"'.format(symbol.lower()), data)
        if not match:
            return None
        
        parts = match.group(1).split('~')
        if len(parts) < 33:
            return None
        
        try:
            # 腾讯 API 字段
            current_price = self._safe_float(parts[3])
            prev_close = self._safe_float(parts[4])
            open_price = self._safe_float(parts[5])
            
            # 最高/最低在 parts[33] 和 parts[34]，格式可能是 "最高/最低/成交额"
            high = self._safe_float(parts[33])
            low = self._safe_float(parts[34]) if len(parts) > 34 else current_price
            
            # 成交量 (手)
            volume = int(self._safe_float(parts[6]))
            
            # 成交额 (元) - 在 parts[35] 或从 parts[32] 解析
            turnover = self._safe_float(parts[35]) if len(parts) > 35 else 0
            
            # 计算涨跌
            change = current_price - prev_close
            change_pct = (change / prev_close * 100) if prev_close > 0 else 0
            
            return {
                'symbol': symbol[2:] if symbol.startswith('sh') or symbol.startswith('sz') else symbol,
                'name': parts[1],
                'price': current_price,
                'change': round(change, 2),
                'change_pct': round(change_pct, 2),
                'open': open_price,
                'high': high,
                'low': low,
                'prev_close': prev_close,
                'volume': volume,
                'turnover': turnover,
            }
        except Exception as e:
            print(f"解析失败：{e}")
            return None
    
    def get_quote(self, symbol: str) -> Optional[Dict]:
        """获取单只股票行情"""
        # 自动添加市场前缀
        if not symbol.startswith('sh') and not symbol.startswith('sz'):
            if symbol.startswith('6'):
                symbol = 'sh' + symbol
            elif symbol.startswith('0') or symbol.startswith('3'):
                symbol = 'sz' + symbol
            else:
                symbol = 'sh' + symbol
        
        url = f"https://qt.gtimg.cn/q={symbol}"
        data = self._fetch_url(url)
        return self._parse_quote(symbol, data)
    
    def get_quotes(self, symbols: List[str]) -> Dict[str, Dict]:
        """批量获取多只股票行情"""
        formatted = []
        for s in symbols:
            if not s.startswith('sh') and not s.startswith('sz'):
                if s.startswith('6'):
                    formatted.append('sh' + s)
                elif s.startswith('0') or s.startswith('3'):
                    formatted.append('sz' + s)
                else:
                    formatted.append('sh' + s)
            else:
                formatted.append(s)
        
        symbol_str = ','.join(formatted)
        url = f"https://qt.gtimg.cn/q={symbol_str}"
        
        data = self._fetch_url(url)
        
        result = {}
        for s in formatted:
            quote = self._parse_quote(s, data)
            if quote:
                code = s[2:] if s.startswith('sh') or s.startswith('sz') else s
                result[code] = quote
        
        return result


# 全局单例
_data_source = None

def get_data_source() -> TencentStockData:
    """获取数据源单例"""
    global _data_source
    if _data_source is None:
        _data_source = TencentStockData()
    return _data_source


if __name__ == "__main__":
    ds = get_data_source()
    
    print("测试腾讯财经数据源...\n")
    
    # 测试单只股票
    quote = ds.get_quote("600519")
    if quote:
        print(f"600519 {quote['name']}")
        print(f"  当前价：{quote['price']}")
        print(f"  涨跌：{quote['change']} ({quote['change_pct']}%)")
        print(f"  今开：{quote['open']}")
        print(f"  最高：{quote['high']}")
        print(f"  最低：{quote['low']}")
        print(f"  昨收：{quote['prev_close']}")
    else:
        print("获取 600519 失败")
    
    # 测试批量
    print("\n批量获取:")
    quotes = ds.get_quotes(["600519", "300750", "000858"])
    for code, q in quotes.items():
        print(f"  {code} {q['name']}: {q['price']} ({q['change_pct']}%)")
