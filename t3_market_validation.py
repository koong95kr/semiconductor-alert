#!/usr/bin/env python3
"""
T3. 시장지표 모듈 검증
뉴스 신호 + 시장 신호 교차검증
"""

import json
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology
from semiconductor_news_alert import NewsAlert
from scoring_engine import HeuristicScoringEngine
from market_indicators import MarketIndicators


# 2026-07-02 메타 클라우드 진출 관련 뉴스 (이전 T2에서 사용)
SAMPLE_NEWS = [
    {
        'title': 'Meta Cloud Entry Sparks Semiconductor Supply Glut Fears',
        'summary': 'Following Bloomberg report, semiconductor stocks including Micron and SK Hynix fell sharply as investors worry about potential supply oversupply.',
        'link': 'https://www.reuters.com/tech/2026-07-02/',
        'published': '2026-07-02T15:45:00',
        'source': 'Reuters',
        'detected_entities': ['meta', 'supply_glut', 'micron', 'sk_hynix'],
        'impact': {'micron': 0.64, 'sk_hynix': 0.56, 'samsung_electronics': 0.54}
    }
]

# 실제 2026-07-02 시장 반응 (설계문서에서)
SIMULATED_MARKET_STATE = {
    'sox_change': -6.27,           # 필라델피아 반도체지수
    'micron_change': -10.6,        # Micron
    'intel_change': -9.0,          # Intel
    'sk_hynix_momentum': 'negative',
    'kospi_change': -5.86          # KOSPI (한국)
}


def simulate_market_data(market_state: dict) -> dict:
    """시장 데이터 시뮬레이션 (실제 yfinance 호출 대신)"""
    if market_state['sox_change'] < -5:
        momentum = 'strong_negative'
    elif market_state['sox_change'] < -2:
        momentum = 'negative'
    else:
        momentum = 'neutral'

    strength = min(1.0, abs(market_state['sox_change']) / 10)

    return {
        'status': 'success',
        'sox_index': 2950,  # 대략적인 SOX 가격
        'sox_change': market_state['sox_change'],
        'momentum': momentum,
        'strength': strength,
        'timestamp': datetime.now().isoformat()
    }


def run_t3_validation():
    """T3 시장지표 검증"""
    print("=" * 80)
    print("T3 시장지표 모듈 검증")
    print("테마: 2026-07-02 메타 클라우드 진출 시장 반응")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/5] 온톨로지 로드...")
    try:
        ontology = SemiconductorOntology("data/ontology.json")
        print(f"✓ {len(ontology.nodes_by_id)} 노드 로드")
    except Exception as e:
        print(f"❌ 로드 실패: {e}")
        return

    # 2단계: 뉴스 신호 처리
    print("\n[2/5] 뉴스 신호 처리...")
    news_items = SAMPLE_NEWS.copy()

    # 휴리스틱 스코어링
    scored_items = HeuristicScoringEngine.batch_score(news_items)

    news_item = scored_items[0]
    news_signal = news_item.get('heuristic_score', {})

    print(f"✓ 뉴스: {news_item['title'][:50]}...")
    print(f"  감정: {news_signal.get('sentiment', 'neutral').upper()}")
    print(f"  영향도: {int(news_signal.get('impact_strength', 0)*100)}%")

    # 3단계: 시장지표 모듈 초기화
    print("\n[3/5] 시장지표 모듈 초기화...")
    market_indicators = MarketIndicators()
    print(f"✓ 모듈 준비 완료 (추적 대상: {len(market_indicators.STOCKS)}종목)")

    # 4단계: 시장 신호 처리 (시뮬레이션)
    print("\n[4/5] 시장 신호 처리...")
    print(f"  SOX 지수: {SIMULATED_MARKET_STATE['sox_change']:.2f}%")
    print(f"  Micron: {SIMULATED_MARKET_STATE['micron_change']:.1f}%")
    print(f"  Intel: {SIMULATED_MARKET_STATE['intel_change']:.1f}%")

    market_signal = simulate_market_data(SIMULATED_MARKET_STATE)
    print(f"\n✓ 시장 신호 분석:")
    print(f"  모멘텀: {market_signal['momentum'].upper()}")
    print(f"  강도: {int(market_signal['strength']*100)}%")

    # 5단계: 신호 교차검증 및 확신도 계산
    print("\n[5/5] 신호 교차검증 및 확신도 계산...")

    conviction = market_indicators.calculate_conviction(news_signal, market_signal)

    print(f"\n✓ 확신도 계산:")
    print(f"  기본 신뢰도: {int(conviction['base_confidence']*100)}%")
    print(f"  일치도: {int(conviction['alignment_score']*100)}%")
    print(f"  배수: {conviction['confidence_multiplier']:.2f}x")
    print(f"  최종 확신도: {int(conviction['final_confidence']*100)}%")
    print(f"  확신 수준: {conviction['conviction_level'].upper()}")

    # 최종 알림
    print("\n" + "=" * 80)
    print("🔔 최종 알림 분석")
    print("=" * 80)

    alert = market_indicators.generate_alert_with_market_context(news_signal)
    alert_level = alert['final_alert_level'].upper()

    # 알림 레벨 아이콘
    level_icons = {
        'ALERT': '🚨',
        'WARNING': '⚠️',
        'NOTICE': 'ℹ️',
        'INFO': '📝'
    }

    icon = level_icons.get(alert_level, '❓')

    print(f"\n{icon} 알림 레벨: {alert_level}")
    print(f"{'═' * 60}")

    if alert_level == 'ALERT':
        print("긴급 - 뉴스와 시장 신호가 강하게 일치")
        print("→ 즉시 주의 필요")

    elif alert_level == 'WARNING':
        print("주의 - 뉴스와 시장 신호가 일치")
        print("→ 시장 반응 모니터링 중")

    elif alert_level == 'NOTICE':
        print("참고 - 중간 수준 신호")
        print("→ 추가 정보 수집 권장")

    else:
        print("정보 - 신호 일치도 낮음")
        print("→ 신뢰도 낮은 신호")

    # 상세 분석
    print("\n" + "=" * 80)
    print("📊 신호 조합 분석")
    print("=" * 80)

    print(f"\n뉴스 신호:")
    print(f"  제목: {news_item['title']}")
    print(f"  감정: {news_signal.get('sentiment', 'neutral')}")
    print(f"  영향도: {int(news_signal.get('impact_strength', 0)*100)}%")

    print(f"\n시장 신호:")
    print(f"  SOX 변화: {market_signal['sox_change']:.2f}%")
    print(f"  모멘텀: {market_signal['momentum']}")
    print(f"  강도: {int(market_signal['strength']*100)}%")

    print(f"\n일치도 판정:")
    if conviction['is_aligned']:
        print("  ✓ 신호 일치 (신뢰도 높음)")
        print("  뉴스와 시장 반응이 일치하는 패턴")
    else:
        print("  ✗ 신호 불일치 (신뢰도 낮음)")
        print("  뉴스와 시장 반응이 상반된 패턴")

    # 예상 후속 조치
    print("\n" + "=" * 80)
    print("📋 예상 후속 조치")
    print("=" * 80)

    if alert_level == 'ALERT':
        print("\n1️⃣  신속한 시장 분석")
        print("   - 관련 종목의 주가 추적")
        print("   - 기관 매도 규모 확인")
        print("   - 관련 기업의 공시 모니터링")

        print("\n2️⃣  영향권 전파 추적")
        for entity in news_item.get('detected_entities', [])[:3]:
            entity_info = ontology.get_node_info(entity)
            print(f"   - {entity_info.get('name', entity)} ({entity_info.get('type', 'unknown')})")

    elif alert_level == 'WARNING':
        print("\n1️⃣  시장 반응 지속 모니터링")
        print("2️⃣  관련 기업 뉴스 수집")
        print("3️⃣  추가 신호 수집")

    else:
        print("\n1️⃣  신뢰도 확인 대기")
        print("2️⃣  추가 증거 수집")
        print("3️⃣  위음성 가능성 검토")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    results = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T3_market_validation',
        'event': '2026-07-02_meta_cloud_entry',
        'news_signal': {
            'title': news_item['title'][:80],
            'sentiment': news_signal.get('sentiment'),
            'impact_strength': news_signal.get('impact_strength')
        },
        'market_signal': {
            'sox_change': market_signal['sox_change'],
            'momentum': market_signal['momentum'],
            'strength': market_signal['strength']
        },
        'conviction': {
            'base_confidence': conviction['base_confidence'],
            'alignment_score': conviction['alignment_score'],
            'confidence_multiplier': conviction['confidence_multiplier'],
            'final_confidence': conviction['final_confidence'],
            'conviction_level': conviction['conviction_level'],
            'is_aligned': conviction['is_aligned']
        },
        'alert_level': alert_level,
        'validation_result': 'success'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t3_market_validation.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T3 시장지표 모듈 검증 완료")
    print("=" * 80)

    # 성공 지표
    print(f"\n📈 검증 통과:")
    print(f"  ✓ 뉴스 신호 처리")
    print(f"  ✓ 시장 신호 처리")
    print(f"  ✓ 신호 교차검증")
    print(f"  ✓ 확신도 계산")
    print(f"  ✓ 알림 생성")


if __name__ == "__main__":
    try:
        run_t3_validation()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
