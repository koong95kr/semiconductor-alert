#!/usr/bin/env python3
"""
T1. 파이프라인 통합
RSS 수집 → 온톨로지 필터 → LLM 스코어링 → 콘솔 알림
"""

import os
from datetime import datetime
from dotenv import load_dotenv
from semiconductor_ontology import SemiconductorOntology
from semiconductor_news_alert import NewsAlert

load_dotenv()


# RSS 피드 URL 목록 (공식 제공 피드만 사용)
RSS_FEEDS = [
    "https://feeds.bloomberg.com/markets/news/rss.xml",  # Bloomberg Markets
    "https://feeds.cnbc.com/id/100003114/rss.xml",  # CNBC Tech
    "https://feeds.cnbc.com/id/100001006/rss.xml",  # CNBC Top News
    "https://feeds.reuters.com/reuters/technologyNews",  # Reuters Tech
    "https://feeds.marketwatch.com/rss/topstories",  # MarketWatch Top Stories
    "https://feeds.finance.yahoo.com/rss/2.0/headline",  # Yahoo Finance
]


def run_pipeline(use_claude: bool = True, verbose: bool = True):
    """파이프라인 실행"""
    timestamp = datetime.now().isoformat()

    print("=" * 80)
    print(f"반도체 산업 뉴스 선제 알림 시스템 — T1 파이프라인")
    print(f"시작: {timestamp}")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/4] 온톨로지 로드 중...")
    ontology = SemiconductorOntology("data/ontology.json")
    print(f"✓ 온톨로지 로드 완료: {len(ontology.nodes_by_id)} 노드")

    # 2단계: RSS 수집
    print("\n[2/4] RSS 피드 수집 중...")
    api_key = os.getenv('ANTHROPIC_API_KEY')
    alert_system = NewsAlert(ontology, api_key=api_key)
    news_items = alert_system.fetch_rss_feeds(RSS_FEEDS)
    print(f"✓ 수집 완료: {len(news_items)} 건의 뉴스")

    # 3단계: 온톨로지 필터링
    print("\n[3/4] 온톨로지 엔티티 매칭 및 영향권 전파 계산 중...")
    filtered_items = alert_system.filter_by_ontology(news_items)
    print(f"✓ 필터링 완료: {len(filtered_items)} 건이 관련 엔티티 포함")

    if not filtered_items:
        print("\n⚠️  관련 뉴스가 없습니다.")
        return

    # 4단계: LLM 스코어링 (선택적)
    if use_claude:
        print("\n[4/4] Claude API로 스코어링 중...")
        scored_items = []
        for i, item in enumerate(filtered_items, 1):
            print(f"  [{i}/{len(filtered_items)}] {item['title'][:50]}...", end=" ", flush=True)
            scored_item = alert_system.score_with_claude(item)
            scored_items.append(scored_item)
            print("✓")
    else:
        scored_items = filtered_items
        print("\n[4/4] LLM 스코어링 스킵 (use_claude=False)")

    # 알림 생성 및 출력
    print("\n" + "=" * 80)
    print("🔔 알림")
    print("=" * 80)

    if not scored_items:
        print("알림할 뉴스가 없습니다.")
        return

    for item in sorted(scored_items, key=lambda x: x.get('claude_score', {}).get('impact_strength', 0), reverse=True)[:10]:
        alert = alert_system.generate_alert(item)
        print(alert)

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장 중...")

    results = {
        'timestamp': timestamp,
        'total_collected': len(news_items),
        'filtered': len(filtered_items),
        'scored': len(scored_items),
        'items': scored_items
    }

    os.makedirs('logs', exist_ok=True)
    log_filename = f"logs/alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(log_filename, 'w', encoding='utf-8') as f:
        # Claude score가 있는 항목만 직렬화
        for item in results['items']:
            if 'ontology' in item:
                del item['ontology']
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"✓ 결과 저장: {log_filename}")
    print("\n" + "=" * 80)
    print("✓ 파이프라인 완료")
    print("=" * 80)


if __name__ == "__main__":
    import json

    # 환경변수로 제어: SKIP_CLAUDE=1 python pipeline.py
    use_claude = os.getenv('SKIP_CLAUDE', '0') != '1'

    try:
        run_pipeline(use_claude=use_claude, verbose=True)
    except Exception as e:
        print(f"\n❌ 파이프라인 오류: {e}")
        import traceback
        traceback.print_exc()
