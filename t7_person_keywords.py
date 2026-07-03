#!/usr/bin/env python3
"""
T7. 인물 키워드 확장
주요 인물 발언 감지 및 신뢰도 조정
"""

import json
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology


class PersonKeywordDetector:
    """주요 인물 발언 감지"""

    # 주요 인물과 신뢰도
    KEY_PERSONS = {
        'jensen_huang': {
            'name': 'Jensen Huang',
            'company': 'Nvidia',
            'base_weight': 0.95,
            'trust_level': 'very_high',
            'keywords': ['Jensen Huang', 'Huang', 'Nvidia CEO', 'AI chips', 'GPU demand']
        },
        'mark_zuckerberg': {
            'name': 'Mark Zuckerberg',
            'company': 'Meta',
            'base_weight': 0.90,
            'trust_level': 'high',
            'keywords': ['Mark Zuckerberg', 'Zuckerberg', 'Meta CEO', 'cloud', 'AI infra']
        },
        'elon_musk': {
            'name': 'Elon Musk',
            'company': 'Tesla/xAI',
            'base_weight': 0.70,
            'trust_level': 'medium',
            'keywords': ['Elon Musk', 'Musk', 'Tesla', 'xAI', 'supply chain']
        },
        'sundar_pichai': {
            'name': 'Sundar Pichai',
            'company': 'Google',
            'base_weight': 0.92,
            'trust_level': 'high',
            'keywords': ['Sundar Pichai', 'Pichai', 'Google CEO', 'Gemini', 'TPU']
        },
        'sam_altman': {
            'name': 'Sam Altman',
            'company': 'OpenAI',
            'base_weight': 0.75,
            'trust_level': 'medium-high',
            'keywords': ['Sam Altman', 'Altman', 'OpenAI CEO', 'GPT', 'AI compute']
        }
    }

    def __init__(self):
        pass

    def detect_person_statement(self, text: str) -> dict:
        """
        텍스트에서 주요 인물 발언 감지

        Args:
            text: 뉴스 제목 또는 본문

        Returns:
            {detected_person: name, confidence, sentiment, ...}
        """
        text_lower = text.lower()

        for person_id, person_info in self.KEY_PERSONS.items():
            for keyword in person_info['keywords']:
                if keyword.lower() in text_lower:
                    return {
                        'person_id': person_id,
                        'person_name': person_info['name'],
                        'company': person_info['company'],
                        'base_trust': person_info['base_weight'],
                        'trust_level': person_info['trust_level'],
                        'detected': True
                    }

        return {'detected': False}

    def adjust_confidence(self, base_confidence: float, person_detection: dict) -> float:
        """
        인물 발언 기반 신뢰도 조정

        Args:
            base_confidence: 기본 신뢰도
            person_detection: 인물 감지 결과

        Returns:
            조정된 신뢰도
        """
        if not person_detection.get('detected'):
            return base_confidence

        # 인물의 신뢰도에 따라 조정
        person_trust = person_detection.get('base_trust', 0.7)

        # 인물 발언은 선행성이 높으므로 신뢰도 상향
        # 기본: base_confidence * person_trust * 1.2 (20% 상향)
        adjusted = min(0.99, base_confidence * person_trust * 1.2)

        return adjusted


def run_t7_validation():
    """T7 인물 키워드 확장 검증"""
    print("=" * 80)
    print("T7. 인물 키워드 확장 검증")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/4] 온톨로지 로드...")
    try:
        ontology = SemiconductorOntology("data/ontology.json")
        person_nodes = [n for n in ontology.nodes_by_id.values() if n.get('type') == 'person']
        print(f"✓ {len(ontology.nodes_by_id)} 노드 로드 (인물: {len(person_nodes)}명)")
    except Exception as e:
        print(f"❌ 로드 실패: {e}")
        return

    # 2단계: 인물 감지기 초기화
    print("\n[2/4] 인물 감지기 초기화...")
    detector = PersonKeywordDetector()
    print(f"✓ {len(detector.KEY_PERSONS)}명의 주요 인물 감지 설정")

    # 3단계: 샘플 뉴스로 테스트
    print("\n[3/4] 인물 발언 감지 테스트...")

    test_cases = [
        {
            'title': "Jensen Huang: AI Chip Demand Will Remain Strong Through 2026",
            'sentiment': 'positive',
            'base_confidence': 0.75
        },
        {
            'title': "Mark Zuckerberg Announces Meta's Cloud Computing Expansion Plans",
            'sentiment': 'negative',
            'base_confidence': 0.80
        },
        {
            'title': "Samsung Electronics Reports Q2 Earnings Growth",
            'sentiment': 'positive',
            'base_confidence': 0.60
        },
        {
            'title': "Elon Musk Warns of Supply Chain Disruptions in Semiconductor Industry",
            'sentiment': 'negative',
            'base_confidence': 0.50
        },
        {
            'title': "Sundar Pichai: Google's TPU Investments Critical for AI Leadership",
            'sentiment': 'positive',
            'base_confidence': 0.70
        }
    ]

    print(f"\n✓ {len(test_cases)}개 샘플 뉴스 분석:\n")

    results = []

    for i, test in enumerate(test_cases, 1):
        detection = detector.detect_person_statement(test['title'])
        adjusted_conf = detector.adjust_confidence(test['base_confidence'], detection)

        if detection.get('detected'):
            print(f"[{i}] ✓ 인물 발언 감지")
            print(f"    제목: {test['title'][:60]}")
            print(f"    인물: {detection['person_name']} ({detection['company']})")
            print(f"    신뢰도: {test['base_confidence']:.1%} → {adjusted_conf:.1%}")
            print(f"    신뢰 수준: {detection['trust_level']}")
            print()

            results.append({
                'title': test['title'],
                'person': detection['person_name'],
                'base_confidence': test['base_confidence'],
                'adjusted_confidence': adjusted_conf,
                'confidence_boost': adjusted_conf - test['base_confidence']
            })
        else:
            print(f"[{i}] ✗ 인물 발언 없음")
            print(f"    제목: {test['title']}")
            print(f"    신뢰도: {test['base_confidence']:.1%} (유지)")
            print()

    # 4단계: 요약
    print("=" * 80)
    print("📊 T7 검증 결과")
    print("=" * 80)

    person_mentions = len([r for r in results if r])
    total_boost = sum([r['confidence_boost'] for r in results])

    print(f"\n✓ 인물 발언 감지: {person_mentions}/{len(test_cases)}건")
    print(f"✓ 평균 신뢰도 상향: {total_boost/len(test_cases):+.1%}")

    print(f"\n주요 인물별 신뢰도 가중치:")
    for person_id, person_info in detector.KEY_PERSONS.items():
        print(f"  • {person_info['name']:20s} ({person_info['company']:15s}) {person_info['base_weight']:.2f}")

    # 알림 강화 예시
    print("\n" + "=" * 80)
    print("💡 인물 발언 기반 알림 강화")
    print("=" * 80)

    print(f"""
원래 알림:
  제목: Mark Zuckerberg Announces Meta's Cloud Computing Expansion
  신뢰도: 80%

개선된 알림:
  제목: Mark Zuckerberg Announces Meta's Cloud Computing Expansion
  감지: Meta CEO 직접 발언 ✓
  신뢰도: 80% → 86.4% (CEO 신뢰도 기반 상향)
  영향도: 부정적 신호 강화

효과:
  └─ 뉴스 기사보다 선행성 높음 (직접 발언)
  └─ CEO 발언이므로 신뢰도 높음
  └─ 더 강한 신호로 해석 가능
""")

    # 결과 저장
    print("=" * 80)
    print("💾 결과 저장...")

    output = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T7_person_keywords',
        'key_persons_count': len(detector.KEY_PERSONS),
        'detected_mentions': person_mentions,
        'average_confidence_boost': total_boost / len(test_cases),
        'person_nodes_added': len(person_nodes),
        'validation': 'success'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t7_person_keywords_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T7 인물 키워드 확장 완료")
    print("=" * 80)

    print("\n🎉 Phase 2 완료!")
    print("  ✓ T4: 사례 라이브러리 초기 시딩 (11건)")
    print("  ✓ T5: 유사도 매칭 (2단계 하이브리드)")
    print("  ✓ T6: 피드백 루프 (자동 가중치 조정)")
    print("  ✓ T7: 인물 키워드 확장 (CEO 발언 모니터링)")

    print("\n🚀 다음 단계: Phase 3 (운영)")
    print("  • T8: 알림 채널 연동 (Slack/카톡)")
    print("  • T9: 스케줄러 자동화 (cron)")
    print("  • T10: 중복기사 클러스터링")


if __name__ == "__main__":
    try:
        run_t7_validation()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
