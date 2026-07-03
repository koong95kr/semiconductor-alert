#!/usr/bin/env python3
"""
T2 실제 RSS 테스트
검증된 RSS 소스로 실제 뉴스 수집 및 분석
"""

import json
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology
from semiconductor_news_alert import NewsAlert
from scoring_engine import HeuristicScoringEngine


# 검증된 RSS 소스들
VERIFIED_RSS_FEEDS = [
    ("Google News - Semiconductor", "https://news.google.com/rss/search?q=semiconductor&hl=en-US&gl=US&ceid=US:en"),
    ("HackerNews", "https://news.ycombinator.com/rss"),
    ("Seeking Alpha", "https://seekingalpha.com/feed.xml"),
    ("TechCrunch", "http://feeds.feedburner.com/TechCrunch/"),
    ("The Verge", "https://www.theverge.com/rss/index.xml"),
]


def run_real_rss_test():
    """실제 RSS 피드로 T2 테스트"""
    print("=" * 80)
    print("T2 실제 RSS 수집 및 분석 테스트")
    print(f"시작: {datetime.now().isoformat()}")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/4] 온톨로지 로드...")
    try:
        ontology = SemiconductorOntology("data/ontology.json")
        print(f"✓ {len(ontology.nodes_by_id)} 노드 로드")
    except Exception as e:
        print(f"❌ 로드 실패: {e}")
        return

    # 2단계: RSS 수집
    print("\n[2/4] 검증된 RSS 피드 수집...")
    alert_system = NewsAlert(ontology, api_key=None)

    collected_items = []
    for feed_name, feed_url in VERIFIED_RSS_FEEDS:
        print(f"  {feed_name}...", end=" ", flush=True)
        try:
            items = alert_system.fetch_rss_feeds([feed_url])
            print(f"✓ ({len(items)}건)")
            collected_items.extend(items)
        except Exception as e:
            print(f"✗ {str(e)[:30]}")

    print(f"\n✓ 총 {len(collected_items)}건 수집됨")

    if not collected_items:
        print("\n⚠️  수집된 뉴스가 없습니다.")
        return

    # 3단계: 온톨로지 필터링
    print("\n[3/4] 온톨로지 필터링 및 영향권 계산...")
    filtered_items = []

    for item in collected_items:
        text = f"{item['title']} {item['summary']}"
        detected = ontology.detect_entities(text)

        if detected:
            item['detected_entities'] = detected
            item['impact'] = ontology.propagate_impact(detected, depth=3)
            filtered_items.append(item)

    filter_rate = int(len(filtered_items) * 100 / max(1, len(collected_items)))
    print(f"✓ {len(filtered_items)}건 필터됨 ({filter_rate}%)")

    if not filtered_items:
        print("\n⚠️  필터된 뉴스가 없습니다.")
        return

    # 4단계: 휴리스틱 스코어링
    print("\n[4/4] 휴리스틱 스코어링...")
    scored_items = HeuristicScoringEngine.batch_score(filtered_items)
    print(f"✓ {len(scored_items)}건 스코어링 완료")

    # 결과 출력
    print("\n" + "=" * 80)
    print("🔔 상위 10개 뉴스")
    print("=" * 80)

    top_items = sorted(
        scored_items,
        key=lambda x: x.get('heuristic_score', {}).get('impact_strength', 0),
        reverse=True
    )[:10]

    for i, item in enumerate(top_items, 1):
        score = item.get('heuristic_score', {})
        sentiment = score.get('sentiment', 'neutral')
        impact = score.get('impact_strength', 0)
        insight = score.get('key_insight', 'N/A')
        entities = item.get('detected_entities', [])

        emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")
        entity_names = [ontology.get_node_info(eid).get('name', eid) for eid in entities]

        print(f"\n[{i:2d}] {emoji} [{int(impact*100):3d}%] {item['title'][:65]}")
        print(f"     🏢 {', '.join(entity_names)}")
        print(f"     📝 {insight}")
        print(f"     📰 {item['source']}")

    # 상세 분석 (상위 3개)
    print("\n" + "=" * 80)
    print("📊 상위 3개 상세 분석")
    print("=" * 80)

    for i, item in enumerate(top_items[:3], 1):
        print(f"\n[{i}] {item['title']}")
        print(f"    출처: {item['source']}")

        entities = item.get('detected_entities', [])
        entity_info = []
        for eid in entities:
            entity = ontology.get_node_info(eid)
            entity_info.append(f"{entity.get('name', eid)} ({entity.get('type', 'unknown')})")

        print(f"    엔티티: {', '.join(entity_info)}")

        impact_dict = item.get('impact', {})
        if impact_dict:
            print(f"    영향권:")
            for target, strength in sorted(impact_dict.items(), key=lambda x: -x[1])[:3]:
                target_name = ontology.get_node_info(target).get('name', target)
                print(f"      └─ {target_name}: {int(strength*100)}%")

    # 통계
    print("\n" + "=" * 80)
    print("📈 통계")
    print("=" * 80)
    print(f"수집: {len(collected_items)}건")
    print(f"필터: {len(filtered_items)}건 ({filter_rate}%)")
    print(f"스코어: {len(scored_items)}건")

    if scored_items:
        sentiments = [s.get('heuristic_score', {}).get('sentiment', 'neutral') for s in scored_items]
        print(f"\n감정 분포:")
        print(f"  🔺 긍정: {sentiments.count('positive')}건")
        print(f"  🔻 부정: {sentiments.count('negative')}건")
        print(f"  ➖ 중립: {sentiments.count('neutral')}건")

        impacts = [s.get('heuristic_score', {}).get('impact_strength', 0) for s in scored_items]
        avg_impact = sum(impacts) / len(impacts) if impacts else 0
        print(f"\n평균 영향도: {int(avg_impact*100)}%")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    results = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T2_real_rss',
        'feeds_tested': len(VERIFIED_RSS_FEEDS),
        'collected': len(collected_items),
        'filtered': len(filtered_items),
        'scored': len(scored_items),
        'top_items': [
            {
                'title': item['title'][:80],
                'source': item['source'],
                'entities': item.get('detected_entities', []),
                'impact': item.get('heuristic_score', {}).get('impact_strength', 0),
                'sentiment': item.get('heuristic_score', {}).get('sentiment', 'neutral')
            }
            for item in top_items[:5]
        ]
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t2_real_rss_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T2 실제 RSS 테스트 완료")
    print("=" * 80)


if __name__ == "__main__":
    try:
        run_real_rss_test()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
