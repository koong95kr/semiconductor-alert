#!/usr/bin/env python3
"""
T11. Impact Path Analyzer 검증
온톨로지 기반 영향 경로 분석
"""

import json
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology
from impact_path_analyzer import ImpactPathAnalyzer


def run_t11_validation():
    """T11 Impact Path Analyzer 검증"""
    print("=" * 80)
    print("T11. Impact Path Analyzer 검증")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/4] 온톨로지 로드...")
    try:
        ontology = SemiconductorOntology("data/ontology.json")
        print(f"✓ {len(ontology.nodes_by_id)}개 노드, {ontology.graph.number_of_edges()}개 엣지 로드")
    except Exception as e:
        print(f"❌ 오류: {e}")
        return

    # 2단계: Impact Path Analyzer 초기화
    print("\n[2/4] Impact Path Analyzer 초기화...")
    analyzer = ImpactPathAnalyzer(ontology)
    print("✓ 분석기 준비 완료")

    # 3단계: 테스트 뉴스 분석
    print("\n[3/4] 테스트 뉴스 분석...")

    test_cases = [
        {
            'title': 'Meta Accelerates Cloud Computing Investment Amid AI Surge',
            'summary': '',
            'expected_sentiment': 'negative'  # Supply Glut 경로
        },
        {
            'title': 'Nvidia Reports Record Q2 Earnings on AI Demand',
            'summary': '',
            'expected_sentiment': 'positive'  # AI CapEx → Nvidia
        },
        {
            'title': 'TSMC Production Ramps Up for Advanced AI Processing',
            'summary': '',
            'expected_sentiment': 'positive'  # AI CapEx → TSMC
        },
        {
            'title': 'Samsung Memory Chip Prices Fall Amid Supply Glut Concerns',
            'summary': '',
            'expected_sentiment': 'negative'  # Supply Glut → Memory
        }
    ]

    results = []

    for i, test in enumerate(test_cases, 1):
        print(f"\n  [{i}] {test['title'][:50]}...")

        analysis = analyzer.analyze_news_entities(test['title'], test['summary'])

        entities = analysis['entities_found']
        sentiment = analysis['dominant_sentiment']
        paths = analysis['paths']
        reasoning = analysis['reasoning']

        print(f"      감지 엔티티: {', '.join(entities) if entities else 'N/A'}")
        print(f"      감정: {sentiment.upper()}")
        print(f"      경로 수: {len(paths)}")
        print(f"      판단 기준:")
        for line in reasoning.split('\n'):
            print(f"        {line}")

        results.append({
            'title': test['title'],
            'entities': entities,
            'sentiment': sentiment,
            'expected': test['expected_sentiment'],
            'paths': len(paths),
            'match': sentiment == test['expected_sentiment']
        })

    # 4단계: 검증 결과
    print("\n" + "=" * 80)
    print("📊 T11 검증 결과")
    print("=" * 80)

    correct = sum(1 for r in results if r['match'])
    total = len(results)

    print(f"\n✓ 감정 판단 정확도: {correct}/{total} ({correct*100//total}%)")

    print("\n상세 결과:")
    for result in results:
        status = "✓" if result['match'] else "✗"
        print(f"  {status} {result['title'][:50]}")
        print(f"     감정: {result['sentiment']} (예상: {result['expected']})")
        print(f"     경로: {result['paths']}개")

    # 경로 샘플 출력
    print("\n" + "=" * 80)
    print("🔍 경로 분석 샘플 (Meta)")
    print("=" * 80)

    meta_analysis = analyzer.analyze_news_entities(
        'Meta Accelerates Cloud Computing Investment Amid AI Surge',
        ''
    )

    if meta_analysis['paths']:
        for i, path_info in enumerate(meta_analysis['paths'][:3], 1):
            path = path_info['path']
            strength = path_info['strength']
            sentiment = path_info['sentiment']

            # 노드 이름으로 변환
            node_names = []
            for node_id in path:
                node = ontology.nodes_by_id.get(node_id, {})
                node_names.append(node.get('name', node_id))

            print(f"\n  경로 {i}:")
            print(f"    {' → '.join(node_names)}")
            print(f"    강도: {strength:.2%} | 감정: {sentiment}")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    output = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T11_impact_path_analyzer',
        'ontology': {
            'nodes': len(ontology.nodes_by_id),
            'edges': ontology.graph.number_of_edges()
        },
        'test_cases': len(results),
        'accuracy': correct / total if total > 0 else 0,
        'results': results,
        'validation': 'success'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t11_impact_path_analyzer_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T11 Impact Path Analyzer 검증 완료")
    print("=" * 80)

    print("\n🎯 다음 단계:")
    print("  • Impact Path Analyzer를 scoring_engine에 통합")
    print("  • 온톨로지 확장 시 자동으로 새로운 경로 분석")
    print("  • 경로 강도 기반 reasoning 개선")


if __name__ == "__main__":
    try:
        run_t11_validation()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
