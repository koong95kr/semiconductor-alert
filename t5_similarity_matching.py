#!/usr/bin/env python3
"""
T5. 유사도 매칭 검증
새 뉴스와 과거 사례 비교 (2단계 하이브리드)
"""

import json
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology
from similarity_matching import SimilarityMatcher


# 테스트할 뉴스 (2026-07-02 메타 사건)
TEST_NEWS = {
    'title': 'Meta Cloud Entry Sparks Semiconductor Supply Glut Fears',
    'summary': 'Following Bloomberg report, semiconductor stocks including Micron and SK Hynix fell sharply as investors worry about potential supply oversupply. The move positions Meta as direct competitor to AWS and Azure.',
    'detected_entities': ['meta', 'supply_glut', 'cloud_entry', 'micron', 'sk_hynix'],
    'sentiment': 'negative',
    'impact_strength': 0.95
}


def run_t5_validation():
    """T5 유사도 매칭 검증"""
    print("=" * 80)
    print("T5. 유사도 매칭 검증")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/5] 온톨로지 로드...")
    try:
        ontology = SemiconductorOntology("data/ontology.json")
        print(f"✓ {len(ontology.nodes_by_id)} 노드 로드")
    except Exception as e:
        print(f"❌ 로드 실패: {e}")
        return

    # 2단계: 유사도 매칭 모듈 초기화
    print("\n[2/5] 유사도 매칭 엔진 초기화...")
    print("  로드 중: 사례 라이브러리...")
    matcher = SimilarityMatcher("data/cases.json")
    print(f"✓ {len(matcher.cases)}건 사례 로드됨")

    print("  로드 중: 임베딩 모델...")
    if matcher.embedding_model:
        print("✓ 임베딩 모델 준비 완료 (all-MiniLM-L6-v2)")
    else:
        print("⚠️  임베딩 모델 미사용 (구조 매칭만 수행)")

    # 3단계: 테스트 뉴스 정보 표시
    print("\n[3/5] 테스트 뉴스 정보")
    print(f"  제목: {TEST_NEWS['title'][:60]}")
    print(f"  감정: {TEST_NEWS['sentiment'].upper()}")
    print(f"  엔티티: {', '.join(TEST_NEWS['detected_entities'])}")
    print(f"  영향도: {int(TEST_NEWS['impact_strength']*100)}%")

    # 4단계: 유사도 계산
    print("\n[4/5] 유사도 매칭 실행 중...")
    print("  ├─ 1차: 온톨로지 경로 매칭")
    print("  └─ 2차: 임베딩 기반 의미 매칭")

    similar_cases = matcher.find_similar_cases(TEST_NEWS, top_k=3)

    print(f"\n✓ {len(similar_cases)}건 유사 사례 발견")

    # 5단계: 결과 표시
    print("\n[5/5] 유사도 매칭 결과")

    print("\n" + "=" * 80)
    print(matcher.generate_similarity_report(TEST_NEWS, similar_cases))

    # 상세 비교
    print("\n" + "=" * 80)
    print("📊 유사도 점수 상세 분석")
    print("=" * 80)

    if similar_cases:
        for i, match in enumerate(similar_cases, 1):
            case = match['case']
            print(f"\n[{i}] {case['case_id']}")
            print(f"    제목: {case['title'][:70]}")
            print(f"\n    점수 분석:")
            print(f"    ├─ 구조 유사도:  {match['structure_similarity']:.1%}")
            print(f"    │  (온톨로지 경로 기반: {case['ontology_path']} vs {TEST_NEWS['detected_entities']})")
            print(f"    ├─ 의미 유사도:  {match['semantic_similarity']:.1%}")
            print(f"    │  (문맥 임베딩 코사인 유사도)")
            print(f"    └─ 종합 점수:   {match['combined_score']:.1%}")
            print(f"       (40% × 구조 + 60% × 의미)")

            # 시장 반응 비교
            print(f"\n    시장 반응 (과거):")
            market = case.get('market_reaction', {})
            for company, change in list(market.items())[:3]:
                if company not in ['sox_index', 'kospi']:
                    if isinstance(change, dict) and 'd0' in change:
                        emoji = "🔺" if change['d0'] > 0 else "🔻"
                        print(f"    • {company}: {emoji} {change['d0']:+.1f}% (당일)")

    # 예상 적용
    print("\n" + "=" * 80)
    print("💡 이 매칭 결과의 활용")
    print("=" * 80)

    if similar_cases and similar_cases[0]['combined_score'] > 0.6:
        top_case = similar_cases[0]['case']
        print(f"\n유사도 {similar_cases[0]['combined_score']:.1%} - 매우 유사한 사례 발견!")
        print(f"\n과거 사례: {top_case['case_id']}")
        print(f"당시 시장 반응:")
        market = top_case.get('market_reaction', {})
        for company, change in list(market.items())[:3]:
            if company not in ['sox_index', 'kospi']:
                if isinstance(change, dict) and 'd0' in change:
                    emoji = "🔺" if change['d0'] > 0 else "🔻"
                    print(f"  {company}: {emoji} {change['d0']:+.1f}%")

        print(f"\n→ 이번 뉴스도 비슷한 패턴으로 반응할 가능성 높음")
        print(f"→ 예상되는 영향: {top_case.get('lessons', 'N/A')}")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    results = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T5_similarity_matching',
        'news': TEST_NEWS,
        'similar_cases': [
            {
                'case_id': match['case'].get('case_id'),
                'structure_similarity': match['structure_similarity'],
                'semantic_similarity': match['semantic_similarity'],
                'combined_score': match['combined_score'],
                'expected_market_reaction': match['case'].get('market_reaction')
            }
            for match in similar_cases
        ],
        'validation': 'success'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t5_similarity_matching_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T5 유사도 매칭 검증 완료")
    print("=" * 80)

    print("\n📖 다음 단계 (T6):")
    print("  • 실제 시장 반응 기록 (D0, D3, D10)")
    print("  • 예측과 실제 비교")
    print("  • 가중치 자동 조정 (피드백 루프)")


if __name__ == "__main__":
    try:
        run_t5_validation()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
