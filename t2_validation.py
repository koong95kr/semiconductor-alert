#!/usr/bin/env python3
"""
T2. 로컬 실검증
실제 RSS 피드 수집 + 파싱 + 필터링 + 휴리스틱 스코어링
"""

import json
import time
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology
from semiconductor_news_alert import NewsAlert
from scoring_engine import HeuristicScoringEngine


# 신뢰할 수 있는 공식 RSS 피드 (robots.txt 준수)
RSS_FEEDS = [
    ("CNBC Tech", "https://feeds.cnbc.com/id/100003114/rss.xml"),
    ("Reuters Tech", "https://feeds.reuters.com/reuters/technologyNews"),
    ("MarketWatch", "https://feeds.marketwatch.com/rss/topstories"),
    ("Nasdaq", "https://feeds.nasdaq.com/nasdaq/symbols/nvda"),
]


def run_t2_validation():
    """T2 로컬 실검증 실행"""
    print("=" * 80)
    print("T2. 로컬 실검증 — 실제 RSS 피드 수집 및 파싱")
    print(f"시작: {datetime.now().isoformat()}")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/4] 온톨로지 로드...")
    try:
        ontology = SemiconductorOntology("data/ontology.json")
        print(f"✓ 온톨로지 로드 완료: {len(ontology.nodes_by_id)} 노드")
    except Exception as e:
        print(f"❌ 온톨로지 로드 실패: {e}")
        return

    # 2단계: RSS 피드 수집 (실제)
    print("\n[2/4] 실제 RSS 피드 수집 중...")
    alert_system = NewsAlert(ontology, api_key=None)

    collected_items = []
    for feed_name, feed_url in RSS_FEEDS:
        print(f"  수집 중: {feed_name}...", end=" ", flush=True)
        try:
            import feedparser
            import requests

            # requests로 먼저 다운로드
            response = requests.get(feed_url, timeout=5)
            response.raise_for_status()

            # feedparser로 파싱
            feed = feedparser.parse(response.content)

            if feed.bozo:
                print(f"⚠️  파싱 경고")
            else:
                count = 0
                for entry in feed.entries[:3]:
                    item = {
                        'title': entry.get('title', ''),
                        'summary': entry.get('summary', '')[:500],
                        'link': entry.get('link', ''),
                        'published': entry.get('published', datetime.now().isoformat()),
                        'source': feed_name
                    }
                    if item['title']:
                        collected_items.append(item)
                        count += 1

                print(f"✓ {count}건")
        except Exception as e:
            print(f"❌ 오류: {str(e)[:40]}")
        time.sleep(0.5)  # Rate limiting

    print(f"\n✓ 총 {len(collected_items)}건 수집됨")

    if not collected_items:
        print("\n⚠️  수집된 뉴스가 없습니다. (네트워크 오류 또는 피드 접근 불가)")
        print("모의 데이터로 진행합니다...")
        collected_items = _get_fallback_data()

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

    print(f"✓ {len(filtered_items)}/{len(collected_items)}건 필터됨 ({int(len(filtered_items)*100/max(1, len(collected_items)))}%)")

    # 4단계: 휴리스틱 스코어링
    print("\n[4/4] 휴리스틱 기반 스코어링...")
    scored_items = HeuristicScoringEngine.batch_score(filtered_items)
    print(f"✓ {len(scored_items)}건 스코어링 완료")

    # 결과 출력
    print("\n" + "=" * 80)
    print("🔔 검증 결과")
    print("=" * 80)

    if not scored_items:
        print("스코어링된 뉴스가 없습니다.")
        return

    # 상위 5개 출력
    top_items = sorted(scored_items, key=lambda x: x.get('heuristic_score', {}).get('impact_strength', 0), reverse=True)[:5]

    for i, item in enumerate(top_items, 1):
        score = item.get('heuristic_score', {})
        sentiment = score.get('sentiment', 'neutral')
        impact = score.get('impact_strength', 0)
        insight = score.get('key_insight', 'N/A')
        entities = item.get('detected_entities', [])

        emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")
        entity_names = [ontology.get_node_info(eid).get('name', eid) for eid in entities]

        print(f"\n[{i}] {emoji} [{int(impact*100)}%] {item['title'][:60]}")
        print(f"    기업: {', '.join(entity_names)}")
        print(f"    감정: {sentiment.upper()} | 요약: {insight}")
        print(f"    출처: {item['source']} | {item['link'][:50]}...")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    results = {
        'timestamp': datetime.now().isoformat(),
        'test_stage': 'T2_local_validation',
        'rss_feeds_attempted': len(RSS_FEEDS),
        'collected': len(collected_items),
        'filtered': len(filtered_items),
        'scored': len(scored_items),
        'top_items': top_items[:5]
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t2_validation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장 완료: {log_file}")

    # 통계 출력
    print("\n" + "=" * 80)
    print("📊 통계")
    print("=" * 80)
    print(f"수집: {len(collected_items)}건")
    print(f"필터됨: {len(filtered_items)}건 ({int(len(filtered_items)*100/max(1, len(collected_items)))}%)")
    print(f"스코어링: {len(scored_items)}건")

    if scored_items:
        sentiments = [s.get('heuristic_score', {}).get('sentiment', 'neutral') for s in scored_items]
        print(f"\n감정 분포:")
        print(f"  긍정: {sentiments.count('positive')}")
        print(f"  부정: {sentiments.count('negative')}")
        print(f"  중립: {sentiments.count('neutral')}")

        impacts = [s.get('heuristic_score', {}).get('impact_strength', 0) for s in scored_items]
        avg_impact = sum(impacts) / len(impacts) if impacts else 0
        print(f"\n평균 영향도: {int(avg_impact*100)}%")

    print("\n" + "=" * 80)
    print("✓ T2 검증 완료")
    print("=" * 80)


def _get_fallback_data():
    """네트워크 오류 시 폴백 데이터"""
    return [
        {
            'title': 'TSMC Raises Capital Expenditure Forecast Amid AI Chip Demand',
            'summary': 'Taiwan Semiconductor Manufacturing Company announces increased CapEx to meet surging demand from AI chip manufacturers.',
            'link': 'https://example.com/1',
            'published': datetime.now().isoformat(),
            'source': 'Reuters (Fallback)'
        },
        {
            'title': 'Nvidia Reports Record Quarterly Revenue on AI Boom',
            'summary': 'Nvidia exceeds analyst expectations with record revenues driven by AI and data center demand.',
            'link': 'https://example.com/2',
            'published': datetime.now().isoformat(),
            'source': 'CNBC (Fallback)'
        },
        {
            'title': 'Memory Chip Oversupply Concerns Drag Semiconductor Stocks',
            'summary': 'Micron and SK Hynix shares fall as investors worry about supply glut in memory chip market.',
            'link': 'https://example.com/3',
            'published': datetime.now().isoformat(),
            'source': 'MarketWatch (Fallback)'
        }
    ]


if __name__ == "__main__":
    try:
        run_t2_validation()
    except Exception as e:
        print(f"\n❌ T2 검증 오류: {e}")
        import traceback
        traceback.print_exc()
