#!/usr/bin/env python3
"""
RSS 피드 소스 테스트
실제로 접근 가능한 피드 찾기
"""

import requests
import feedparser
from datetime import datetime


# 다양한 RSS 소스 (공개 + 무료)
RSS_SOURCES = [
    # 1. 기술 뉴스
    ("Medium Tech", "https://medium.com/tag/technology/latest?format=rss"),
    ("Dev.to", "https://dev.to/api/articles?top=7&tag=technology"),
    ("HackerNews RSS", "https://news.ycombinator.com/rss"),

    # 2. 금융/투자
    ("Yahoo Finance Top Stories", "https://feeds.finance.yahoo.com/rss/2.0/headline"),
    ("Seeking Alpha", "https://seekingalpha.com/feed.xml"),

    # 3. 기술 회사 공식 블로그
    ("Nvidia Blog", "https://nvidianews.nvidia.com/rss/latest"),
    ("Intel Newsroom", "https://www.intel.com/content/www/en/en/news.html.rss"),
    ("TSMC IR", "https://investor.tsmc.com/events-and-news"),

    # 4. 뉴스 API (무료)
    ("NewsAPI - Semiconductors", "https://newsapi.org/v1/articles?source=techcrunch&sortBy=latest&apiKey=demo"),
    ("Google News - Tech", "https://news.google.com/rss/search?q=semiconductor&hl=en-US&gl=US&ceid=US:en"),

    # 5. 기술 매체 (대안)
    ("TechCrunch", "http://feeds.feedburner.com/TechCrunch/"),
    ("The Verge", "https://www.theverge.com/rss/index.xml"),
    ("AnandTech", "https://www.anandtech.com/rss/"),
]


def test_rss_source(name: str, url: str) -> dict:
    """RSS 소스 테스트"""
    result = {
        'name': name,
        'url': url,
        'status': 'unknown',
        'items': 0,
        'error': None
    }

    try:
        # 피드 다운로드
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, timeout=10, headers=headers)
        response.raise_for_status()

        # 파싱
        feed = feedparser.parse(response.content)

        if feed.bozo:
            result['status'] = 'warning'
            result['error'] = 'Parsing warning'
        else:
            result['status'] = 'success'

        result['items'] = len(feed.entries)

        # 샘플 아이템 출력
        if feed.entries:
            result['sample'] = {
                'title': feed.entries[0].get('title', '')[:60],
                'source': feed.feed.get('title', 'Unknown')
            }

    except requests.exceptions.Timeout:
        result['status'] = 'timeout'
        result['error'] = 'Request timeout'
    except requests.exceptions.ConnectionError as e:
        result['status'] = 'connection_error'
        result['error'] = str(e)[:50]
    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)[:50]

    return result


def main():
    print("=" * 80)
    print("RSS 피드 소스 테스트")
    print(f"시작: {datetime.now().isoformat()}")
    print("=" * 80)

    results = []
    success_count = 0

    for name, url in RSS_SOURCES:
        print(f"\n테스트: {name}...", end=" ", flush=True)
        result = test_rss_source(name, url)
        results.append(result)

        if result['status'] == 'success':
            print(f"✓ ({result['items']}개 항목)")
            if 'sample' in result:
                print(f"   └─ 샘플: {result['sample']['title']}")
            success_count += 1
        elif result['status'] == 'warning':
            print(f"⚠️  경고 ({result['items']}개 항목)")
        elif result['status'] == 'timeout':
            print(f"⏱️  타임아웃")
        else:
            print(f"✗ {result['status']}: {result['error']}")

    # 결과 요약
    print("\n" + "=" * 80)
    print("📊 결과 요약")
    print("=" * 80)

    working = [r for r in results if r['status'] == 'success']
    print(f"\n✓ 정상 작동: {len(working)}/{len(RSS_SOURCES)}")

    if working:
        print("\n권장 RSS 소스:")
        for r in working:
            print(f"  - {r['name']}: {r['items']}개 항목")
            print(f"    URL: {r['url']}")

    # 최고의 소스 찾기
    if working:
        best = max(working, key=lambda x: x['items'])
        print(f"\n🏆 가장 풍부한 소스: {best['name']} ({best['items']}개 항목)")

    # JSON 저장
    import json
    import os
    os.makedirs('logs', exist_ok=True)
    with open('logs/rss_test_results.json', 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'results': results,
            'success_count': success_count,
            'total_tested': len(RSS_SOURCES)
        }, f, ensure_ascii=False, indent=2)

    print(f"\n✓ 결과 저장: logs/rss_test_results.json")
    print("=" * 80)


if __name__ == "__main__":
    main()
