"""
시장 지표 모듈
SOX, 선물, 개별주 시간외 거래 등으로 뉴스 신호 교차검증
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class MarketIndicators:
    """시장 지표 조회 및 분석"""

    # 추적 대상 종목
    STOCKS = {
        'SOX': '^GSPC',           # Philadelphia Semiconductor Index
        'MICRON': 'MU',           # Micron Technology
        'NVIDIA': 'NVDA',         # Nvidia
        'INTEL': 'INTC',          # Intel
        'SK_HYNIX_ADR': 'HXSCL',  # SK Hynix (ADR)
        'SAMSUNG_ADR': 'SSNLF',   # Samsung Electronics (ADR)
        'TSMC': 'TSM',            # TSMC
        'ASML': 'ASML',           # ASML
        'AMD': 'AMD',             # AMD
        'BROADCOM': 'AVGO'        # Broadcom
    }

    FUTURES = {
        'NQ=F': 'Nasdaq 100 Futures',
        'ES=F': 'S&P 500 Futures',
        'MES=F': 'Micro E-mini S&P 500 Futures'
    }

    def __init__(self):
        self.last_fetch = None
        self.cache = {}

    def get_stock_data(self, symbol: str, period: str = '5d') -> Optional[Dict]:
        """종목 데이터 조회"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)

            if hist.empty:
                return None

            # 최근 2일 데이터
            recent = hist.tail(2)

            if len(recent) < 2:
                return None

            prev_close = recent.iloc[0]['Close']
            curr_close = recent.iloc[-1]['Close']
            change_pct = ((curr_close - prev_close) / prev_close) * 100

            # 고가, 저가
            high_52w = hist['High'].max()
            low_52w = hist['Low'].min()

            return {
                'symbol': symbol,
                'current_price': float(curr_close),
                'previous_price': float(prev_close),
                'change_percent': float(change_pct),
                'high_52w': float(high_52w),
                'low_52w': float(low_52w),
                'volume': int(recent.iloc[-1]['Volume']),
                'timestamp': hist.index[-1].isoformat()
            }
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            return None

    def get_sector_momentum(self) -> Dict:
        """반도체 섹터 모멘텀 계산"""
        try:
            sox = self.get_stock_data('GSPC', period='5d')
            if not sox:
                return {'status': 'error', 'message': 'Failed to fetch SOX data'}

            # SOX 변화 분석
            change = sox['change_percent']

            if change < -5:
                momentum = 'strong_negative'
                strength = min(1.0, abs(change) / 10)
            elif change < -2:
                momentum = 'negative'
                strength = abs(change) / 5
            elif change > 5:
                momentum = 'strong_positive'
                strength = min(1.0, change / 10)
            elif change > 2:
                momentum = 'positive'
                strength = change / 5
            else:
                momentum = 'neutral'
                strength = 0.3

            return {
                'status': 'success',
                'sox_index': sox['current_price'],
                'sox_change': change,
                'momentum': momentum,
                'strength': strength,
                'timestamp': sox['timestamp']
            }
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    def get_related_stocks(self) -> Dict[str, Dict]:
        """반도체 관련 주요 종목 조회"""
        stocks_data = {}

        for name, symbol in list(self.STOCKS.items())[1:]:  # SOX 제외
            data = self.get_stock_data(symbol, period='3d')
            if data:
                stocks_data[name] = data

        return stocks_data

    def get_risk_sentiment(self) -> Dict:
        """시장 위험 심리 조사"""
        try:
            # VIX 대신 시장 광역 지수로 판단
            sp500_data = self.get_stock_data('^GSPC', period='5d')
            nq100_data = self.get_stock_data('^NDX', period='5d')

            if not sp500_data:
                return {'status': 'error', 'message': 'Failed to fetch data'}

            # 변화가 크면 위험회피 강함
            avg_change = (sp500_data['change_percent'] + (nq100_data['change_percent'] if nq100_data else 0)) / 2

            if avg_change < -3:
                sentiment = 'high_risk_aversion'
                strength = min(1.0, abs(avg_change) / 10)
            elif avg_change < -1:
                sentiment = 'risk_aversion'
                strength = abs(avg_change) / 5
            else:
                sentiment = 'risk_on'
                strength = 0.3

            return {
                'status': 'success',
                'sentiment': sentiment,
                'strength': strength,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    def calculate_conviction(self, news_signal: Dict, market_signal: Dict) -> Dict:
        """
        뉴스 신호 + 시장 신호 결합 → 확신도 조정
        """
        base_confidence = news_signal.get('impact_strength', 0.5)
        sentiment = news_signal.get('sentiment', 'neutral')

        market_momentum = market_signal.get('momentum', 'neutral')
        market_strength = market_signal.get('strength', 0.3)

        # 일치도 점수
        alignment_score = 0.0

        # 부정 뉴스 + 약세 시장
        if sentiment == 'negative' and market_momentum in ['negative', 'strong_negative']:
            alignment_score = 1.0
            confidence_multiplier = 1.5

        # 긍정 뉴스 + 강세 시장
        elif sentiment == 'positive' and market_momentum in ['positive', 'strong_positive']:
            alignment_score = 0.9
            confidence_multiplier = 1.3

        # 뉴스와 시장이 반대 방향
        elif (sentiment == 'negative' and market_momentum in ['positive', 'strong_positive']) or \
             (sentiment == 'positive' and market_momentum in ['negative', 'strong_negative']):
            alignment_score = 0.2
            confidence_multiplier = 0.6

        # 중립적 시장
        else:
            alignment_score = 0.5
            confidence_multiplier = 1.0

        # 최종 확신도
        final_confidence = min(0.99, base_confidence * confidence_multiplier)

        return {
            'base_confidence': base_confidence,
            'alignment_score': alignment_score,
            'confidence_multiplier': confidence_multiplier,
            'final_confidence': final_confidence,
            'conviction_level': self._get_conviction_level(final_confidence),
            'is_aligned': alignment_score > 0.7
        }

    @staticmethod
    def _get_conviction_level(confidence: float) -> str:
        """확신도 → 단계"""
        if confidence >= 0.85:
            return 'very_high'
        elif confidence >= 0.70:
            return 'high'
        elif confidence >= 0.55:
            return 'moderate'
        else:
            return 'low'

    def generate_alert_with_market_context(self, news_item: Dict) -> Dict:
        """시장 컨텍스트와 함께 알림 생성"""
        # 시장 신호 조회
        market_signal = self.get_sector_momentum()

        if market_signal.get('status') != 'success':
            # 시장 데이터 불가 시 뉴스만 사용
            return {
                'news': news_item,
                'market_status': 'unavailable',
                'conviction': None,
                'final_alert_level': self._estimate_alert_level(news_item)
            }

        # 확신도 계산
        conviction = self.calculate_conviction(news_item, market_signal)

        # 최종 알림 단계
        alert_level = self._get_alert_level(conviction['final_confidence'], conviction['is_aligned'])

        return {
            'news': news_item,
            'market_signal': market_signal,
            'conviction': conviction,
            'final_alert_level': alert_level,
            'timestamp': datetime.now().isoformat()
        }

    @staticmethod
    def _estimate_alert_level(news_item: Dict) -> str:
        """뉴스만으로 알림 단계 추정"""
        impact = news_item.get('impact_strength', 0.5)
        if impact >= 0.85:
            return 'warning'
        elif impact >= 0.65:
            return 'notice'
        else:
            return 'info'

    @staticmethod
    def _get_alert_level(confidence: float, is_aligned: bool) -> str:
        """확신도 + 일치도 → 알림 단계"""
        if not is_aligned:
            return 'info'  # 신뢰도 낮음

        if confidence >= 0.85:
            return 'alert'  # 긴급
        elif confidence >= 0.70:
            return 'warning'  # 주의
        else:
            return 'notice'  # 참고

    def get_full_market_snapshot(self) -> Dict:
        """전체 시장 스냅샷"""
        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'sector_momentum': self.get_sector_momentum(),
            'risk_sentiment': self.get_risk_sentiment(),
            'related_stocks': self.get_related_stocks()
        }
        return snapshot
