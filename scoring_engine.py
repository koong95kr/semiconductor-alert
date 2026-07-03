"""
휴리스틱 기반 스코어링 엔진 (Claude API 대체)
키워드 분석, 감정 점수, 영향도 계산
"""

import re
from typing import Dict, List


class HeuristicScoringEngine:
    """규칙 기반 뉴스 스코어링"""

    # 부정 키워드
    NEGATIVE_KEYWORDS = [
        'glut', 'oversupply', '과잉', '공급과잉', 'supply glut',
        'drop', 'decline', 'fell', 'fall', 'collapse', '급락', '하락',
        'concern', '우려', 'worry', 'warning', '경고',
        'risk', '위험', 'threat', '위협', 'challenges',
        'loss', '손실', 'deficit', '적자', 'negative',
        'weak', '약세', 'bearish', 'downturn', '침체',
        'cancel', '취소', 'postpone', '연기', 'delay'
    ]

    # 긍정 키워드
    POSITIVE_KEYWORDS = [
        'surge', 'boom', 'growth', '성장', '급증', 'demand',
        'strong', '강', 'robust', '견고', 'bullish', '강세',
        'expand', '확장', 'expansion', '증설', 'capacity',
        'record', '기록', 'beat', '상회', 'exceed',
        'opportunity', '기회', 'positive', 'gain', '상승',
        'recovery', '회복', 'upside', 'momentum'
    ]

    # 중립 키워드
    NEUTRAL_KEYWORDS = [
        'report', '보고', 'announce', '발표', 'says', '말',
        'according', '따르면', 'plans', '계획', 'expects',
        'analyst', '분석가', 'estimate', '추정', 'guidance',
        'outlook', '전망', 'review', '검토'
    ]

    # 도메인 특화: Supply Glut 신호 (반도체에 부정적)
    SUPPLY_GLUT_PATTERNS = [
        'meta cloud', 'amazon cloud', 'google cloud',  # 하이퍼스케일러 자체 인프라
        'in-house', 'proprietary chip', 'custom silicon',  # 자체 칩 개발
        'vertical integration', 'supply chain', 'self-sufficient'  # 수직통합
    ]

    def score_article(self, title: str, summary: str, detected_entities: List[str]) -> Dict:
        """
        뉴스 기사 점수화
        반환: {relevance, sentiment, impact_strength, key_insight, reasoning}
        """
        text = f"{title} {summary}".lower()

        # 1. 감정 분석
        sentiment_result = self._analyze_sentiment(text)
        sentiment = sentiment_result['sentiment']
        reasoning = sentiment_result.get('reasoning', '')

        # 2. 관련성 점수 (엔티티 수 기반)
        relevance = min(0.95, 0.5 + len(detected_entities) * 0.15)

        # 3. 영향 강도 (엔티티 수 + 감정 강도)
        impact_strength = self._calculate_impact(text, sentiment, len(detected_entities))

        # 4. 핵심 요약 생성
        key_insight = self._generate_insight(title, sentiment)

        return {
            'relevance': round(relevance, 2),
            'sentiment': sentiment['type'],
            'impact_strength': round(impact_strength, 2),
            'key_insight': key_insight,
            'reasoning': reasoning
        }

    def _analyze_sentiment(self, text: str) -> Dict:
        """감정 분석 (긍정/부정/중립)"""
        negative_count = sum(1 for kw in self.NEGATIVE_KEYWORDS if kw in text)
        positive_count = sum(1 for kw in self.POSITIVE_KEYWORDS if kw in text)

        reasoning_parts = []

        # 도메인 특화: Supply Glut 신호
        has_meta = 'meta' in text
        has_amazon = 'amazon' in text or 'aws' in text
        has_google = 'google' in text
        has_cloud = 'cloud' in text or 'computing' in text
        has_inhouse = 'in-house' in text or 'inhouse' in text or 'proprietary' in text

        # Meta/Amazon/Google + Cloud = Supply Glut 신호
        if (has_meta or has_amazon or has_google) and (has_cloud or has_inhouse):
            negative_count += 3
            company = 'Meta' if has_meta else ('Amazon' if has_amazon else 'Google')
            reasoning_parts.append(f"• {company}의 자체 클라우드/칩 개발 감지 → 기존 반도체 공급자 수요 감소 우려 (Supply Glut)")

        if negative_count > positive_count:
            strength = min(0.9, 0.3 + negative_count * 0.15)
            if not reasoning_parts:
                reasoning_parts.append(f"• 부정 키워드 {negative_count}개 감지: 반도체 업계에 부정적 신호")
            reasoning = "\n".join(reasoning_parts)
            return {
                'sentiment': {'type': 'negative', 'strength': strength},
                'reasoning': reasoning
            }
        elif positive_count > negative_count:
            strength = min(0.9, 0.3 + positive_count * 0.15)
            if not reasoning_parts:
                reasoning_parts.append(f"• 긍정 키워드 {positive_count}개 감지: 반도체 수요 증가 신호")
            reasoning = "\n".join(reasoning_parts)
            return {
                'sentiment': {'type': 'positive', 'strength': strength},
                'reasoning': reasoning
            }
        else:
            reasoning = "• 긍정/부정 신호 균형 → 중립"
            return {
                'sentiment': {'type': 'neutral', 'strength': 0.5},
                'reasoning': reasoning
            }

    def _calculate_impact(self, text: str, sentiment: Dict, entity_count: int) -> float:
        """영향 강도 계산"""
        base_impact = 0.5

        # 엔티티 기반
        entity_factor = min(0.3, entity_count * 0.1)

        # 감정 기반
        sentiment_factor = sentiment.get('strength', 0.5) * 0.4

        # 경급음 (느낌표, 대문자) 기반
        urgency_factor = 0.0
        if '!' in text or text.count(text.upper()) > len(text) * 0.1:
            urgency_factor = 0.15

        impact = min(0.95, base_impact + entity_factor + sentiment_factor + urgency_factor)
        return impact

    def _generate_insight(self, title: str, sentiment: Dict) -> str:
        """핵심 요약 생성"""
        # 제목에서 주요 단어 추출 (명사, 동사 위주)
        words = re.findall(r'\b\w{4,}\b', title)
        key_words = words[:2] if words else ['분석']

        sentiment_type = sentiment['type']
        if sentiment_type == 'negative':
            return f"{' '.join(key_words)}: 부정적 신호 감지"
        elif sentiment_type == 'positive':
            return f"{' '.join(key_words)}: 긍정적 신호 감지"
        else:
            return f"{' '.join(key_words)}: 중립 정보"

    @staticmethod
    def batch_score(articles: List[Dict]) -> List[Dict]:
        """여러 기사 일괄 점수화"""
        engine = HeuristicScoringEngine()
        scored = []

        for article in articles:
            score = engine.score_article(
                title=article.get('title', ''),
                summary=article.get('summary', ''),
                detected_entities=article.get('detected_entities', [])
            )
            article['heuristic_score'] = score
            scored.append(article)

        return scored
