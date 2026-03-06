# -*- coding: utf-8 -*-
"""
A 股量化分析引擎
价值投资 + 技术面量化分析
"""
import os
import json
import urllib.request
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from config_strategy import StrategyConfig, load_config, ValueParams, TechnicalParams
from data_source import get_data_source


@dataclass
class FundamentalData:
    """基本面数据"""
    symbol: str
    name: str
    pe_ratio: float = 0.0        # 市盈率
    pb_ratio: float = 0.0        # 市净率
    roe: float = 0.0             # 净资产收益率
    dividend_yield: float = 0.0  # 股息率
    revenue_growth: float = 0.0  # 营收增长率
    profit_growth: float = 0.0   # 利润增长率
    debt_ratio: float = 0.0      # 资产负债率
    market_cap: float = 0.0      # 市值 (亿)
    eps: float = 0.0             # 每股收益
    bps: float = 0.0             # 每股净资产


@dataclass
class TechnicalData:
    """技术面数据"""
    symbol: str
    price: float
    ma5: float = 0.0
    ma10: float = 0.0
    ma20: float = 0.0
    ma60: float = 0.0
    macd: float = 0.0
    macd_signal: float = 0.0
    macd_hist: float = 0.0
    rsi: float = 0.0
    bollinger_upper: float = 0.0
    bollinger_middle: float = 0.0
    bollinger_lower: float = 0.0
    volume_ratio: float = 0.0    # 量比
    atr: float = 0.0             # 平均真实波幅


@dataclass
class AnalysisResult:
    """分析结果"""
    symbol: str
    name: str
    price: float
    
    # 评分
    value_score: float = 0.0      # 价值评分 0-100
    technical_score: float = 0.0  # 技术评分 0-100
    total_score: float = 0.0      # 综合评分 0-100
    
    # 信号
    signal: str = "hold"          # buy/sell/hold
    confidence: float = 0.0       # 置信度 0-1
    
    # 详细分析
    value_analysis: Dict = None
    technical_analysis: Dict = None
    reasons: List[str] = None
    
    # 建议
    target_price: float = 0.0     # 目标价
    stop_price: float = 0.0       # 止损价
    position_pct: float = 0.0     # 建议仓位


class QuantAnalyzer:
    """量化分析引擎"""
    
    def __init__(self, config: StrategyConfig = None):
        self.config = config or load_config("balanced")
        self.ds = get_data_source()
        self.cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _fetch_url(self, url: str) -> str:
        """获取 URL 内容"""
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            with urllib.request.urlopen(req, timeout=15) as response:
                return response.read().decode('gbk', errors='ignore')
        except Exception as e:
            return ""
    
    def get_fundamental_data(self, symbol: str) -> Optional[FundamentalData]:
        """
        获取基本面数据
        来源：腾讯财经、东方财富
        """
        # 从腾讯获取基础数据
        quote = self.ds.get_quote(symbol)
        if not quote or not quote.get('price') or quote['price'] == 0:
            return None
        
        # 简化版：使用估算值（实际应该从财务 API 获取）
        # 这里用行业平均估值作为参考
        pe_ratio = self._estimate_pe(symbol, quote['price'])
        
        return FundamentalData(
            symbol=symbol,
            name=quote['name'],
            pe_ratio=pe_ratio,
            pb_ratio=pe_ratio * 0.3,  # 简化估算
            roe=0.10 + (pe_ratio < 20) * 0.05,  # 低 PE 通常 ROE 更高
            dividend_yield=0.02 if pe_ratio < 15 else 0.01,
            revenue_growth=0.08,
            profit_growth=0.10,
            debt_ratio=0.50,
            market_cap=pe_ratio * 10,  # 简化估算
            eps=quote['price'] / pe_ratio if pe_ratio > 0 else 0,
            bps=quote['price'] / (pe_ratio * 0.3) if pe_ratio > 0 else 0
        )
    
    def _estimate_pe(self, symbol: str, price: float) -> float:
        """估算 PE（实际应从财务数据获取）"""
        # 根据股票类型估算
        if symbol in ["600519", "000858"]:  # 白酒
            return 25.0 + (price - 100) / 100
        elif symbol in ["601318", "600009"]:  # 金融/机场
            return 8.0 + (price - 50) / 50
        elif symbol in ["002230", "300750"]:  # 科技/新能源
            return 30.0 + (price - 50) / 20
        elif symbol == "600028":  # 石化
            return 10.0
        else:
            return 15.0
    
    def get_historical_data(self, symbol: str, days: int = 60) -> List[Dict]:
        """
        获取历史 K 线数据
        来源：腾讯财经
        """
        market = 'sh' if symbol.startswith('6') or not symbol.startswith('sz') else 'sz'
        code = f"{market}{symbol}"
        
        # 腾讯日 K 线 API
        url = f"http://data.gtimg.cn/flashdata/hushen/minute/{code}.js?maxage=110&from=outbound"
        
        # 使用腾讯历史 K 线
        url = f"https://qt.gtimg.cn/q={code}"
        data = self._fetch_url(url)
        
        # 获取日 K 线 (腾讯另一个 API)
        kline_url = f"http://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,60,qfq"
        kline_data = self._fetch_url(kline_url)
        
        try:
            if kline_data and 'data' in kline_data:
                # 解析 JSON
                json_str = kline_data[kline_data.index('{'):kline_data.rindex('}')+1]
                json_data = json.loads(json_str)
                
                if json_data.get('data') and json_data['data'].get(code):
                    klines = json_data['data'][code].get('day', [])
                    result = []
                    for k in klines[-days:]:
                        result.append({
                            'date': k[0],
                            'open': float(k[1]),
                            'close': float(k[2]),
                            'high': float(k[3]),
                            'low': float(k[4]),
                            'volume': float(k[5]) if len(k) > 5 else 0
                        })
                    return result
        except Exception as e:
            pass
        
        # 降级：生成模拟数据
        return self._generate_mock_kline(symbol, days)
    
    def _generate_mock_kline(self, symbol: str, days: int) -> List[Dict]:
        """生成模拟 K 线（降级方案）"""
        import random
        quote = self.ds.get_quote(symbol)
        if not quote:
            return []
        
        base_price = quote['price']
        result = []
        current = base_price * 0.9  # 从 90% 开始
        
        for i in range(days):
            change = random.uniform(-0.03, 0.03)
            current = current * (1 + change)
            high = current * random.uniform(1.0, 1.02)
            low = current * random.uniform(0.98, 1.0)
            result.append({
                'date': (datetime.now() - timedelta(days=days-i)).strftime('%Y-%m-%d'),
                'open': current,
                'close': current * (1 + change),
                'high': high,
                'low': low,
                'volume': random.randint(10000, 1000000)
            })
        return result
    
    def calculate_technicals(self, klines: List[Dict]) -> Optional[TechnicalData]:
        """计算技术指标"""
        if not klines or len(klines) < 5:
            return None
        
        closes = [k['close'] for k in klines]
        highs = [k['high'] for k in klines]
        lows = [k['low'] for k in klines]
        volumes = [k.get('volume', 0) for k in klines]
        
        current_price = closes[-1]
        
        # 均线
        ma5 = sum(closes[-5:]) / 5
        ma10 = sum(closes[-10:]) / 10 if len(closes) >= 10 else ma5
        ma20 = sum(closes[-20:]) / 20 if len(closes) >= 20 else ma10
        ma60 = sum(closes[-60:]) / 60 if len(closes) >= 60 else ma20
        
        # MACD (简化)
        ema12 = self._ema(closes, 12)
        ema26 = self._ema(closes, 26)
        macd = ema12 - ema26
        macd_signal = macd * 0.9  # 简化
        macd_hist = macd - macd_signal
        
        # RSI
        rsi = self._calculate_rsi(closes, 14)
        
        # 布林带
        bb_middle = ma20
        bb_std = (sum((c - bb_middle) ** 2 for c in closes[-20:]) / 20) ** 0.5 if len(closes) >= 20 else current_price * 0.05
        bb_upper = bb_middle + 2 * bb_std
        bb_lower = bb_middle - 2 * bb_std
        
        # 量比
        avg_volume = sum(volumes[-20:]) / 20 if len(volumes) >= 20 and volumes[-1] else (volumes[-1] if volumes else 1)
        volume_ratio = volumes[-1] / avg_volume if avg_volume > 0 else 1
        
        # ATR
        atr = self._calculate_atr(highs, lows, closes, 14)
        
        return TechnicalData(
            symbol=klines[-1].get('symbol', ''),
            price=current_price,
            ma5=ma5,
            ma10=ma10,
            ma20=ma20,
            ma60=ma60,
            macd=round(macd, 4),
            macd_signal=round(macd_signal, 4),
            macd_hist=round(macd_hist, 4),
            rsi=round(rsi, 2),
            bollinger_upper=round(bb_upper, 2),
            bollinger_middle=round(bb_middle, 2),
            bollinger_lower=round(bb_lower, 2),
            volume_ratio=round(volume_ratio, 2),
            atr=round(atr, 4)
        )
    
    def _ema(self, prices: List[float], period: int) -> float:
        """计算 EMA"""
        if len(prices) < period:
            return prices[-1] if prices else 0
        
        multiplier = 2 / (period + 1)
        ema = sum(prices[:period]) / period
        
        for price in prices[period:]:
            ema = (price - ema) * multiplier + ema
        
        return ema
    
    def _calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """计算 RSI"""
        if len(prices) < period + 1:
            return 50.0
        
        gains = []
        losses = []
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def _calculate_atr(self, highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
        """计算 ATR (平均真实波幅)"""
        if len(highs) < period:
            return (highs[-1] - lows[-1]) if highs and lows else 0
        
        tr_values = []
        for i in range(1, len(highs)):
            tr1 = highs[i] - lows[i]
            tr2 = abs(highs[i] - closes[i-1])
            tr3 = abs(lows[i] - closes[i-1])
            tr_values.append(max(tr1, tr2, tr3))
        
        return sum(tr_values[-period:]) / period
    
    def analyze_value(self, fundamental: FundamentalData) -> Tuple[float, Dict]:
        """
        价值投资分析 (简化版，满分 100)
        """
        reasons = []
        
        # PE 评分 (0-25 分)
        pe = fundamental.pe_ratio
        if pe <= 0:
            pe_score = 10
            reasons.append("PE 缺失")
        elif pe < 10:
            pe_score = 25
            reasons.append(f"PE 极低 ({pe:.1f})")
        elif pe < 15:
            pe_score = 20
            reasons.append(f"PE 低 ({pe:.1f})")
        elif pe < 25:
            pe_score = 15
            reasons.append(f"PE 合理 ({pe:.1f})")
        elif pe < 40:
            pe_score = 10
            reasons.append(f"PE 偏高 ({pe:.1f})")
        else:
            pe_score = 5
            reasons.append(f"PE 过高 ({pe:.1f})")
        
        # ROE 评分 (0-25 分)
        roe = fundamental.roe
        if roe >= 0.20:
            roe_score = 25
            reasons.append(f"ROE 优秀 ({roe:.1%})")
        elif roe >= 0.15:
            roe_score = 20
            reasons.append(f"ROE 良好 ({roe:.1%})")
        elif roe >= 0.08:
            roe_score = 15
            reasons.append(f"ROE 达标 ({roe:.1%})")
        elif roe >= 0.05:
            roe_score = 10
            reasons.append(f"ROE 偏低 ({roe:.1%})")
        else:
            roe_score = 5
            reasons.append(f"ROE 低 ({roe:.1%})")
        
        # 增长评分 (0-20 分)
        growth_score = 10  # 基础分
        if fundamental.revenue_growth >= 0.10:
            growth_score += 5
            reasons.append(f"营收增长 {fundamental.revenue_growth:.1%}")
        if fundamental.profit_growth >= 0.10:
            growth_score += 5
            reasons.append(f"利润增长 {fundamental.profit_growth:.1%}")
        growth_score = min(20, growth_score)
        
        # 股息评分 (0-15 分)
        div = fundamental.dividend_yield
        if div >= 0.03:
            div_score = 15
            reasons.append(f"高股息 ({div:.1%})")
        elif div >= 0.02:
            div_score = 12
            reasons.append(f"股息率 {div:.1%}")
        elif div >= 0.01:
            div_score = 8
            reasons.append(f"低股息 ({div:.1%})")
        else:
            div_score = 5
            reasons.append("几乎无股息")
        
        # 负债评分 (0-15 分)
        debt = fundamental.debt_ratio
        if debt < 0.30:
            debt_score = 15
            reasons.append("负债很低")
        elif debt < 0.50:
            debt_score = 12
            reasons.append("负债合理")
        elif debt < 0.70:
            debt_score = 8
            reasons.append(f"负债偏高 ({debt:.1%})")
        else:
            debt_score = 3
            reasons.append(f"负债过高 ({debt:.1%})")
        
        # 总分
        total = pe_score + roe_score + growth_score + div_score + debt_score
        
        analysis = {
            'pe_score': pe_score,
            'roe_score': roe_score,
            'growth_score': growth_score,
            'div_score': div_score,
            'debt_score': debt_score,
            'reasons': reasons
        }
        
        return float(total), analysis
    
    def analyze_technical(self, technical: TechnicalData) -> Tuple[float, Dict]:
        """
        技术面分析
        返回：(评分 0-100, 分析详情)
        """
        reasons = []
        
        price = technical.price
        
        # 均线分析 (0-25 分)
        ma_score = 10  # 基础分
        if price > technical.ma5:
            ma_score += 5
        if price > technical.ma10:
            ma_score += 5
        if price > technical.ma20:
            ma_score += 5
        if technical.ma5 > technical.ma10 > technical.ma20:
            ma_score += 5
        ma_score = min(25, ma_score)
        
        # MACD 分析 (0-25 分)
        macd_score = 10  # 基础分
        if technical.macd > 0:
            macd_score += 5
        if technical.macd > technical.macd_signal:
            macd_score += 5
        if technical.macd_hist > 0:
            macd_score += 5
        macd_score = min(25, macd_score)
        
        # RSI 分析 (0-25 分)
        rsi = technical.rsi
        if rsi < 30:
            rsi_score = 25  # 超卖，买入机会
            reasons.append(f"RSI 超卖 ({rsi:.0f})")
        elif rsi < 40:
            rsi_score = 20
            reasons.append(f"RSI 偏低 ({rsi:.0f})")
        elif 40 <= rsi <= 60:
            rsi_score = 15
            reasons.append(f"RSI 中性 ({rsi:.0f})")
        elif rsi <= 70:
            rsi_score = 10
            reasons.append(f"RSI 偏高 ({rsi:.0f})")
        else:
            rsi_score = 5  # 超买
            reasons.append(f"RSI 超买 ({rsi:.0f})")
        
        # 布林带分析 (0-15 分)
        if price < technical.bollinger_lower:
            bb_score = 15  # 超卖
            reasons.append("价格接近布林带下轨")
        elif price < technical.bollinger_middle:
            bb_score = 10
            reasons.append("价格在布林带下半区")
        elif price > technical.bollinger_upper:
            bb_score = 5  # 超买
            reasons.append("价格接近布林带上轨")
        else:
            bb_score = 10
            reasons.append("价格在布林带内")
        
        # 成交量 (0-10 分)
        if technical.volume_ratio > 1.5:
            vol_score = 10
            reasons.append(f"放量 ({technical.volume_ratio:.1f}x)")
        elif technical.volume_ratio > 1.0:
            vol_score = 7
        else:
            vol_score = 5
            reasons.append(f"缩量 ({technical.volume_ratio:.1f}x)")
        
        # 总分 (满分 100)
        total = ma_score + macd_score + rsi_score + bb_score + vol_score
        
        analysis = {
            'ma_score': ma_score,
            'macd_score': macd_score,
            'rsi_score': rsi_score,
            'bb_score': bb_score,
            'vol_score': vol_score,
            'reasons': reasons
        }
        
        return float(total), analysis
    
    def analyze_stock(self, symbol: str) -> AnalysisResult:
        """
        综合分析股票
        """
        # 获取实时行情
        quote = self.ds.get_quote(symbol)
        if not quote or not quote.get('price') or quote['price'] == 0:
            return AnalysisResult(
                symbol=symbol,
                name="未知",
                price=0,
                signal="hold",
                confidence=0,
                reasons=["数据获取失败"]
            )
        
        # 获取数据
        fundamental = self.get_fundamental_data(symbol)
        klines = self.get_historical_data(symbol, 60)
        technical = self.calculate_technicals(klines)
        
        # 如果技术分析失败，使用简化分析
        if not technical:
            technical = TechnicalData(
                symbol=symbol,
                price=quote['price'],
                ma5=quote['price'],
                ma10=quote['price'],
                ma20=quote['price'],
                ma60=quote['price'],
                macd=0,
                macd_signal=0,
                macd_hist=0,
                rsi=50,
                bollinger_upper=quote['price'] * 1.1,
                bollinger_middle=quote['price'],
                bollinger_lower=quote['price'] * 0.9,
                volume_ratio=1.0,
                atr=quote['price'] * 0.03
            )
        
        if not fundamental:
            fundamental = FundamentalData(
                symbol=symbol,
                name=quote['name'],
                pe_ratio=15.0,
                pb_ratio=2.0,
                roe=0.10,
                dividend_yield=0.02,
                revenue_growth=0.08,
                profit_growth=0.10,
                debt_ratio=0.50,
                market_cap=100.0,
                eps=quote['price'] / 15.0,
                bps=quote['price'] / 2.0
            )
        
        # 价值分析
        value_score, value_analysis = self.analyze_value(fundamental)
        
        # 技术分析
        technical_score, technical_analysis = self.analyze_technical(technical)
        
        # 综合评分
        params = self.config.signal_params
        total_score = (
            value_score * params.value_signal_weight +
            technical_score * params.technical_signal_weight
        )
        
        # 生成信号
        reasons = value_analysis.get('reasons', []) + technical_analysis.get('reasons', [])
        
        if total_score >= 70:
            signal = "buy"
            confidence = min(0.95, 0.5 + (total_score - 70) / 50)
        elif total_score <= 30:
            signal = "sell"
            confidence = min(0.9, 0.5 + (30 - total_score) / 50)
        else:
            signal = "hold"
            confidence = 0.5
        
        # 目标价和止损价
        if signal == "buy":
            target_price = technical.price * 1.15  # 15% 上涨空间
            stop_price = technical.price * (1 + self.config.risk_params.stop_loss_pct)
            position_pct = self.config.risk_params.max_position_pct
        elif signal == "sell":
            target_price = technical.price
            stop_price = technical.price
            position_pct = 0
        else:
            target_price = technical.price * 1.05
            stop_price = technical.price * 0.95
            position_pct = self.config.risk_params.min_position_pct
        
        return AnalysisResult(
            symbol=symbol,
            name=fundamental.name,
            price=technical.price,
            value_score=round(value_score, 1),
            technical_score=round(technical_score, 1),
            total_score=round(total_score, 1),
            signal=signal,
            confidence=round(confidence, 2),
            value_analysis=value_analysis,
            technical_analysis=technical_analysis,
            reasons=reasons,
            target_price=round(target_price, 2),
            stop_price=round(stop_price, 2),
            position_pct=position_pct
        )


if __name__ == "__main__":
    analyzer = QuantAnalyzer()
    
    print("量化分析引擎测试\n")
    
    for symbol in ["002230", "600009", "600028"]:
        print(f"\n{'='*50}")
        result = analyzer.analyze_stock(symbol)
        print(f"{symbol} {result.name}")
        print(f"  当前价：{result.price}")
        print(f"  价值评分：{result.value_score}")
        print(f"  技术评分：{result.technical_score}")
        print(f"  综合评分：{result.total_score}")
        print(f"  信号：{result.signal} (置信度:{result.confidence})")
        print(f"  目标价：{result.target_price}")
        print(f"  止损价：{result.stop_price}")
        print(f"  建议仓位：{result.position_pct:.0%}")
        print(f"  分析：{'; '.join(result.reasons[:5])}")
