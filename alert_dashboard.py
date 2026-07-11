#!/usr/bin/env python3
"""
알림 대시보드 - 최신 알림을 한눈에 보기
"""

import sys
import json
import os
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def load_latest_alert():
    """최신 알림 파일 로드"""
    logs_dir = Path("logs")

    # JSON 파일 목록 (최신순)
    json_files = sorted(
        logs_dir.glob("*.json"),
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )

    # T2 또는 T3 결과 찾기
    for file in json_files:
        if "t2_real_rss" in file.name or "t3_market" in file.name:
            with open(file, 'r', encoding='utf-8') as f:
                return json.load(f), file.name

    return None, None


def print_dashboard():
    """알림 대시보드 출력"""
    print("\n" + "=" * 80)
    print("🔔 반도체 관련주 선제 알림 시스템 — 알림 대시보드")
    print("=" * 80)

    alert_data, filename = load_latest_alert()

    if not alert_data:
        print("\n알림이 없습니다.")
        return

    print(f"\n📋 파일: {filename}")
    print(f"⏰ 생성: {alert_data.get('timestamp', 'N/A')}\n")

    # T2 결과 (RSS 기반)
    if 't2_real_rss' in filename:
        print("=" * 80)
        print("📰 실시간 뉴스 기반 알림")
        print("=" * 80)

        print(f"\n수집: {alert_data.get('collected')}건")
        print(f"필터: {alert_data.get('filtered')}건")
        print(f"스코어: {alert_data.get('scored')}건\n")

        print("🎯 상위 알림 (Impact 95%):\n")

        for i, item in enumerate(alert_data.get('top_items', [])[:5], 1):
            title = item['title']
            entities = item.get('entities', [])
            impact = item.get('impact', 0)
            sentiment = item.get('sentiment', 'neutral')

            # 감정 아이콘
            emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")

            print(f"[{i}] {emoji} [{int(impact*100)}%] {title[:65]}")
            print(f"    기업: {', '.join(entities)}")
            print(f"    출처: {item['source']}\n")

    # T3 결과 (시장 신호)
    elif 't3_market' in filename:
        print("=" * 80)
        print("📊 시장 신호 기반 알림")
        print("=" * 80)

        news = alert_data.get('news_signal', {})
        market = alert_data.get('market_signal', {})
        conviction = alert_data.get('conviction', {})
        alert_level = alert_data.get('alert_level', 'unknown')

        print(f"\n뉴스 신호:")
        print(f"  제목: {news.get('title', 'N/A')[:70]}")
        print(f"  감정: {news.get('sentiment', 'N/A').upper()}")
        print(f"  영향도: {int(news.get('impact_strength', 0)*100)}%")

        print(f"\n시장 신호:")
        print(f"  SOX 변화: {market.get('sox_change', 0):.2f}%")
        print(f"  모멘텀: {market.get('momentum', 'N/A').upper()}")
        print(f"  강도: {int(market.get('strength', 0)*100)}%")

        print(f"\n확신도:")
        print(f"  기본: {int(conviction.get('base_confidence', 0)*100)}%")
        print(f"  일치도: {int(conviction.get('alignment_score', 0)*100)}%")
        print(f"  배수: {conviction.get('confidence_multiplier', 1):.2f}x")
        print(f"  최종: {int(conviction.get('final_confidence', 0)*100)}% ({conviction.get('conviction_level', 'unknown').upper()})")

        print(f"\n🚨 알림 레벨: {alert_level.upper()}")
        if alert_level == 'alert':
            print("   → 긴급 (뉴스 + 시장 신호 강하게 일치)")
        elif alert_level == 'warning':
            print("   → 주의 (뉴스 + 시장 신호 일치)")
        elif alert_level == 'notice':
            print("   → 참고 (중간 수준 신호)")
        else:
            print("   → 정보 (신호 일치도 낮음)")

    print("\n" + "=" * 80)
    print("💾 전체 로그 파일:")
    print("=" * 80)

    logs_dir = Path("logs")
    recent_files = sorted(
        logs_dir.glob("*.json"),
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )[:10]

    for file in recent_files:
        mtime = datetime.fromtimestamp(file.stat().st_mtime)
        size = file.stat().st_size / 1024  # KB
        print(f"  📄 {file.name:<50} ({mtime.strftime('%H:%M:%S')}) {size:>6.1f}KB")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    print_dashboard()
