#!/usr/bin/env python3
"""로컬 모의 데이터로 파이프라인 테스트"""

import json
from semiconductor_ontology import SemiconductorOntology
from semiconductor_news_alert import NewsAlert


# 모의 뉴스 데이터
MOCK_NEWS = [
    {
        'title': 'Meta to Enter Cloud Computing Business, Raising Concerns About AI Chip Supply Glut',
        'summary': 'Bloomberg reports that Meta is planning to launch its own cloud computing service, which could further exacerbate concerns about oversupply in the semiconductor industry.',
        'link': 'https://example.com/1',
        'published': '2026-07-02',
        'source': 'Bloomberg'
    },
    {
        'title': 'Nvidia Reports Strong Q2 Earnings, AI Demand Remains Robust',
        'summary': 'Nvidia exceeded expectations with record revenues driven by continued demand for AI chips. The company projects sustained growth.',
        'link': 'https://example.com/2',
        'published': '2026-07-02',
        'source': 'Reuters'
    },
    {
        'title': 'TSMC Planning Capacity Expansion Amid AI Boom',
        'summary': 'Taiwan Semiconductor Manufacturing Company announces plans to significantly expand chip production capacity to meet surging AI-related demand.',
        'link': 'https://example.com/3',
        'published': '2026-07-01',
        'source': 'CNBC'
    },
    {
        'title': 'Micron Stock Falls on Supply Glut Concerns',
        'summary': 'Micron Technology shares declined as investors worry about semiconductor oversupply amid slowing data center demand.',
        'link': 'https://example.com/4',
        'published': '2026-06-30',
        'source': 'MarketWatch'
    },
    {
        'title': 'SK Hynix Shares Drop Following Meta Cloud Entry Report',
        'summary': 'SK Hynix stock fell as concerns mount about memory chip supply oversupply following news of Meta entering cloud computing.',
        'link': 'https://example.com/5',
        'published': '2026-07-02',
        'source': 'Yonhap'
    },
    {
        'title': 'Apple Releases New iPhone 15',
        'summary': 'Apple announced the new iPhone 15 with enhanced AI capabilities and new processor technology.',
        'link': 'https://example.com/6',
        'published': '2026-07-02',
        'source': 'Reuters'
    }
]


def test_pipeline():
    """파이프라인 로컬 테스트"""
    print("=" * 80)
    print("T1 파이프라인 로컬 테스트")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/3] 온톨로지 로드...")
    ontology = SemiconductorOntology("data/ontology.json")
    print(f"✓ {len(ontology.nodes_by_id)} 노드 로드됨")

    # 2단계: 온톨로지 필터링
    print("\n[2/3] 온톨로지 엔티티 매칭 및 영향권 전파...")
    alert_system = NewsAlert(ontology)

    filtered_items = []
    for item in MOCK_NEWS:
        text = f"{item['title']} {item['summary']}"
        detected = ontology.detect_entities(text)

        if detected:
            item['detected_entities'] = detected
            impact = ontology.propagate_impact(detected, depth=3)
            item['impact'] = impact
            filtered_items.append(item)
            print(f"  ✓ {item['title'][:50]}...")
            print(f"    감지 엔티티: {', '.join([ontology.get_node_info(e).get('name', e) for e in detected])}")

    print(f"\n✓ {len(filtered_items)}/{len(MOCK_NEWS)}건 관련 뉴스 필터됨")

    # 3단계: 알림 생성
    print("\n[3/3] 알림 생성...")
    print("\n" + "=" * 80)
    print("🔔 생성된 알림")
    print("=" * 80)

    for i, item in enumerate(filtered_items, 1):
        entities = item.get('detected_entities', [])
        entity_names = [ontology.get_node_info(eid).get('name', eid) for eid in entities]

        # 영향도 계산
        impact_score = max(item.get('impact', {}).values()) if item.get('impact') else 0

        alert = f"""\n[{i}] {item['title']}
    기업: {', '.join(entity_names)}
    영향도: {int(impact_score*100)}%
    출처: {item['source']} | {item['link']}"""

        print(alert)

        # 영향권 전파 경로 표시
        if len(entities) <= 2:
            for entity in entities:
                print(f"\n    ├─ {ontology.get_node_info(entity).get('name', entity)} 영향권:")
                for target, strength in sorted(item.get('impact', {}).items(), key=lambda x: -x[1])[:3]:
                    target_name = ontology.get_node_info(target).get('name', target)
                    print(f"    │  └─ {target_name}: {int(strength*100)}%")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과를 logs/test_result.json에 저장 중...")

    results = {
        'test_type': 'local_mock_data',
        'total_mock_news': len(MOCK_NEWS),
        'filtered': len(filtered_items),
        'items': filtered_items
    }

    import os
    os.makedirs('logs', exist_ok=True)
    with open('logs/test_result.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print("✓ 저장 완료")
    print("\n" + "=" * 80)
    print("✓ T1 로컬 테스트 성공!")
    print("=" * 80)


if __name__ == "__main__":
    test_pipeline()
