#!/usr/bin/env python3
"""
T2 역사적 사건 테스트
설계문서의 2026-07-02 메타 클라우드 진출 사건 기반
"""

import json
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology
from semiconductor_news_alert import NewsAlert
from scoring_engine import HeuristicScoringEngine


# 실제 2026-07-02 메타 클라우드 진출 관련 뉴스 (설계문서 사례)
HISTORICAL_NEWS = [
    {
        'title': 'Bloomberg: Meta to Enter Cloud Computing Business, Threatening Current Providers',
        'summary': 'Meta is considering launching its own cloud computing service, which could intensify competition and raise concerns about AI chip supply oversupply. The move would position Meta as a direct competitor to hyperscalers like Amazon and Microsoft.',
        'link': 'https://www.bloomberg.com/news/articles/2026-07-02-meta-cloud',
        'published': '2026-07-02T14:30:00',
        'source': 'Bloomberg (Original)'
    },
    {
        'title': 'Meta Cloud Entry Sparks Semiconductor Supply Glut Fears',
        'summary': 'Following Bloomberg report, semiconductor stocks including Micron and SK Hynix fell sharply as investors worry about potential supply oversupply. Analysts point to Meta cloud expansion as a trigger for demand reduction.',
        'link': 'https://www.reuters.com/tech/2026-07-02/meta-cloud-glut',
        'published': '2026-07-02T15:45:00',
        'source': 'Reuters'
    },
    {
        'title': 'Memory Chip Stocks Tumble: Micron Down 10.6%, SK Hynix Down 9.3%',
        'summary': 'Memory semiconductor stocks including Micron Technology and SK Hynix experienced significant declines following news of Meta planning cloud computing expansion. Investors cite supply glut concerns.',
        'link': 'https://www.marketwatch.com/story/2026-07-02-memory-stocks-tumble',
        'published': '2026-07-02T16:20:00',
        'source': 'MarketWatch'
    },
    {
        'title': 'Philadelphia Semiconductor Index Falls 6.27% on Meta Cloud Announcement',
        'summary': 'The Semiconductor Index declined significantly amid broader concerns about supply oversupply triggered by Meta cloud announcement. Industry analysts debate long-term implications.',
        'link': 'https://www.cnbc.com/news/2026-07-02/sox-decline',
        'published': '2026-07-02T17:00:00',
        'source': 'CNBC'
    },
    {
        'title': 'Samsung Electronics, SK Hynix Plummet in Seoul Market After Meta News',
        'summary': 'Korean semiconductor giants Samsung Electronics and SK Hynix fell sharply on July 3 (next trading day) following Meta cloud announcement. KOSPI index broke 8,000 level.',
        'link': 'https://www.yonhapnews.com/article/2026-07-03/samsung-sk',
        'published': '2026-07-03T09:00:00',
        'source': 'Yonhap News'
    },
    {
        'title': 'CoreWeave Stock Surges on Meta Cloud Outsourcing Speculation',
        'summary': 'CoreWeave, a specialized AI cloud provider, saw its stock rise significantly as investors speculate Meta may outsource infrastructure. The move threatens demand for traditional memory chip suppliers.',
        'link': 'https://example.com/coreweave-surge',
        'published': '2026-07-02T18:30:00',
        'source': 'Tech Insider'
    },
    {
        'title': 'ASML, Applied Materials: Equipment Makers Brace for Demand Weakness',
        'summary': 'Semiconductor equipment manufacturers ASML and Applied Materials face potential headwinds if Meta cloud entry reduces capex among chipmakers. Supply chain concerns mount.',
        'link': 'https://example.com/equipment-makers',
        'published': '2026-07-02T19:00:00',
        'source': 'Seeking Alpha'
    },
    {
        'title': 'Intel Stock Declines Amid Broad Semiconductor Selloff',
        'summary': 'Intel shares fell as part of broader semiconductor sector decline following Meta cloud announcement. Investors worry about reduced demand for custom chips.',
        'link': 'https://example.com/intel-decline',
        'published': '2026-07-02T17:45:00',
        'source': 'Financial Times'
    },
    {
        'title': 'Nvidia Holds Ground But Faces Uncertainty Over AI Chip Demand',
        'summary': 'While Nvidia outperformed peers, the company faces questions about sustained AI demand as Meta enters the market. Investors debate implications for GPU suppliers.',
        'link': 'https://example.com/nvidia-uncertainty',
        'published': '2026-07-02T18:00:00',
        'source': 'TechCrunch'
    },
    {
        'title': 'TSMC May Face Headwinds from Meta Cloud Expansion, Analysts Say',
        'summary': 'Taiwan Semiconductor Manufacturing Company could see reduced demand from chipmakers if Meta cloud reduces need for custom silicon. Demand forecast questions emerge.',
        'link': 'https://example.com/tsmc-headwinds',
        'published': '2026-07-02T19:30:00',
        'source': 'DigiTimes'
    }
]


def run_historical_test():
    """역사적 사건으로 T2 테스트"""
    print("=" * 80)
    print("T2 역사적 사건 테스트")
    print("테마: 2026-07-02 메타 클라우드 진출 → 반도체 시장 반응")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/4] 온톨로지 로드...")
    try:
        ontology = SemiconductorOntology("data/ontology.json")
        print(f"✓ {len(ontology.nodes_by_id)} 노드 로드")
    except Exception as e:
        print(f"❌ 로드 실패: {e}")
        return

    # 2단계: 역사적 뉴스 입력
    print("\n[2/4] 역사적 뉴스 로드...")
    collected_items = HISTORICAL_NEWS
    print(f"✓ {len(collected_items)}건 로드됨 (2026-07-02~07-03)")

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

    filter_rate = int(len(filtered_items) * 100 / len(collected_items))
    print(f"✓ {len(filtered_items)}건 필터됨 ({filter_rate}%)")

    # 4단계: 휴리스틱 스코어링
    print("\n[4/4] 휴리스틱 스코어링...")
    scored_items = HeuristicScoringEngine.batch_score(filtered_items)
    print(f"✓ {len(scored_items)}건 스코어링 완료")

    # 결과 출력
    print("\n" + "=" * 80)
    print("📰 2026-07-02 메타 클라우드 진출 관련 뉴스")
    print("=" * 80)

    # 시간순으로 정렬
    sorted_items = sorted(scored_items, key=lambda x: x['published'])

    for i, item in enumerate(sorted_items, 1):
        score = item.get('heuristic_score', {})
        sentiment = score.get('sentiment', 'neutral')
        impact = score.get('impact_strength', 0)
        insight = score.get('key_insight', 'N/A')
        entities = item.get('detected_entities', [])

        emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")
        entity_names = [ontology.get_node_info(eid).get('name', eid) for eid in entities]

        # 시간 추출
        published = item['published'].split('T')[1][:5] if 'T' in item['published'] else ''

        print(f"\n[{i:2d}] {emoji} [{int(impact*100):3d}%] {published} — {item['title'][:55]}")
        print(f"     기업: {', '.join(entity_names)}")
        print(f"     내용: {insight}")

    # 상세 분석
    print("\n" + "=" * 80)
    print("🔍 사건 흐름 분석")
    print("=" * 80)

    # Meta 관련 뉴스 추출
    meta_news = [item for item in sorted_items if 'meta' in ' '.join(item.get('detected_entities', [])).lower()]

    print(f"\n📍 Meta 관련 뉴스: {len(meta_news)}건")

    if meta_news:
        first = meta_news[0]
        print(f"\n1️⃣  발단 (2026-07-02 오전):")
        print(f"   {first['title']}")
        print(f"   출처: {first['source']}")

        # 영향권 분석
        impact_dict = first.get('impact', {})
        print(f"\n2️⃣  영향 전파 경로:")
        for target, strength in sorted(impact_dict.items(), key=lambda x: -x[1])[:5]:
            target_name = ontology.get_node_info(target).get('name', target)
            print(f"   Meta → {target_name}: {int(strength*100)}%")

    # 주가 영향 분석
    negative_news = [item for item in sorted_items if item.get('heuristic_score', {}).get('sentiment') == 'negative']
    print(f"\n3️⃣  부정적 영향 (주가 하락):")
    for item in negative_news[:3]:
        entities = item.get('detected_entities', [])
        entity_names = [ontology.get_node_info(eid).get('name', eid) for eid in entities]
        print(f"   {item['title'][:60]}")
        print(f"   대상: {', '.join(entity_names)}")

    # 통계
    print("\n" + "=" * 80)
    print("📊 사건 분석 통계")
    print("=" * 80)
    print(f"\n수집: {len(collected_items)}건")
    print(f"필터: {len(filtered_items)}건 ({filter_rate}%)")
    print(f"스코어: {len(scored_items)}건")

    sentiments = [s.get('heuristic_score', {}).get('sentiment', 'neutral') for s in scored_items]
    print(f"\n감정 분포:")
    print(f"  🔺 긍정: {sentiments.count('positive')}건")
    print(f"  🔻 부정: {sentiments.count('negative')}건")
    print(f"  ➖ 중립: {sentiments.count('neutral')}건")

    impacts = [s.get('heuristic_score', {}).get('impact_strength', 0) for s in scored_items]
    avg_impact = sum(impacts) / len(impacts) if impacts else 0
    print(f"\n평균 영향도: {int(avg_impact*100)}%")

    # 설계문서와의 비교
    print("\n" + "=" * 80)
    print("🔄 설계문서 검증")
    print("=" * 80)

    expected_impacts = {
        'micron': 0.64,
        'sk_hynix': 0.56,
        'samsung_electronics': 0.54,
        'coreweave': 0.90,
        'nvidia': 0.60
    }

    print("\n설계문서 예상 영향도 vs 실제 온톨로지 계산:")
    for entity_id, expected in expected_impacts.items():
        entity = ontology.get_node_info(entity_id)
        entity_name = entity.get('name', entity_id)

        # Meta에서 출발한 영향도 계산
        source_impact = ontology.propagate_impact(['meta'], depth=3)
        actual = source_impact.get(entity_id, 0)

        status = "✓" if abs(actual - expected) < 0.2 else "△"
        print(f"  {status} {entity_name}: 예상 {expected:.2f}, 실제 {actual:.2f}")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    results = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T2_historical_2026_07_02',
        'event': 'Meta Cloud Entry Announcement',
        'event_date': '2026-07-02',
        'collected': len(collected_items),
        'filtered': len(filtered_items),
        'filter_rate': filter_rate,
        'scored': len(scored_items),
        'sentiment_distribution': {
            'positive': sentiments.count('positive'),
            'negative': sentiments.count('negative'),
            'neutral': sentiments.count('neutral')
        },
        'average_impact': avg_impact,
        'top_items': [
            {
                'title': item['title'][:80],
                'source': item['source'],
                'published': item['published'],
                'sentiment': item.get('heuristic_score', {}).get('sentiment'),
                'impact': item.get('heuristic_score', {}).get('impact_strength')
            }
            for item in sorted(scored_items, key=lambda x: x.get('heuristic_score', {}).get('impact_strength', 0), reverse=True)[:5]
        ]
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t2_historical_2026_07_02.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T2 역사적 사건 테스트 완료")
    print("=" * 80)


if __name__ == "__main__":
    try:
        run_historical_test()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
