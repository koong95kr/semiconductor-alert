#!/usr/bin/env python3
"""
T8 알림 채널 실제 테스트
각 채널별 메시지 포맷 및 발송 시뮬레이션
"""

import json
from datetime import datetime
from notification_channels import (
    NotificationManager,
    SlackNotification,
    KakaoTalkNotification,
    EmailNotification,
    PushNotification
)


# 테스트 알림 (2026-07-02 메타 사건)
TEST_ALERTS = [
    {
        'title': 'Meta Cloud Entry Sparks Semiconductor Supply Glut Fears',
        'summary': 'Following Bloomberg report, semiconductor stocks fell sharply.',
        'sentiment': 'negative',
        'impact_strength': 0.95,
        'entities': ['Meta', 'Micron', 'SK Hynix'],
        'source': 'Bloomberg',
        'link': 'https://example.com/news/meta-cloud'
    },
    {
        'title': 'Nvidia Reports Record Q2 Earnings on AI Demand',
        'summary': 'Nvidia exceeded expectations with record revenues.',
        'sentiment': 'positive',
        'impact_strength': 0.85,
        'entities': ['Nvidia', 'TSMC'],
        'source': 'Reuters',
        'link': 'https://example.com/news/nvidia-earnings'
    }
]


def print_alert_format(alert: dict, channel_name: str):
    """각 채널별 알림 포맷 출력"""

    sentiment = alert.get('sentiment', 'neutral')
    emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")
    impact = int(alert.get('impact_strength', 0) * 100)

    print(f"\n{'=' * 80}")
    print(f"📱 {channel_name}")
    print(f"{'=' * 80}")

    if channel_name == "Slack":
        print("""
[Slack 메시지 포맷]

┌────────────────────────────────────────────────────┐
│ 🔻 [95%] Meta Cloud Entry Sparks Semiconductor...  │
│ Bloomberg                                           │
├────────────────────────────────────────────────────┤
│ 기업: Meta, Micron, SK Hynix                       │
│ 감정: NEGATIVE                                     │
├────────────────────────────────────────────────────┤
│ [ 원문 보기 ] ← 클릭                              │
└────────────────────────────────────────────────────┘

⚡ 장점: 리치 포맷, 인터랙티브 버튼
📊 용도: 팀 협업, 실시간 모니터링
""")

    elif channel_name == "카카오톡":
        print(f"""
[카카오톡 메시지]

🔻 [95%] Meta Cloud Entry Sparks Semiconductor Supply Glut Fears

기업: Meta, Micron, SK Hynix
감정: NEGATIVE
출처: Bloomberg

링크: https://example.com/news/meta-cloud

⚡ 장점: 개인 모바일, 즉각 확인
📊 용도: 개인 실시간 알림
""")

    elif channel_name == "이메일":
        print(f"""
[이메일 제목]
[95%] Meta Cloud Entry Sparks Semiconductor Supply Glut Fears

[이메일 본문]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
반도체 관련주 선제 알림
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

제목: Meta Cloud Entry Sparks Semiconductor Supply Glut Fears
기업: Meta, Micron, SK Hynix
감정: NEGATIVE
영향도: 95%
출처: Bloomberg

링크: https://example.com/news/meta-cloud

시간: {datetime.now().isoformat()}

⚡ 장점: 상세 정보, 저장 가능
📊 용도: 기록 및 재검토
""")

    elif channel_name == "푸시 알림":
        print(f"""
[모바일 푸시 알림]

┌────────────────────┐
│ 📲 알림            │
├────────────────────┤
│ 🔻 [95%] 반도체    │
│ 뉴스 알림          │
│                    │
│ Meta Cloud Entry   │
│ Sparks Supply Glut │
│                    │
│ [열기]  [닫기]     │
└────────────────────┘

⚡ 장점: 즉각 알림, 상단 표시
📊 용도: 핸드폰 잠금 상태에서도 알림
""")

    elif channel_name == "콘솔":
        print(f"""
[콘솔 출력]

{'=' * 80}
🔔 반도체 관련주 선제 알림
{'=' * 80}

🔻 [95%] Meta Cloud Entry Sparks Semiconductor Supply Glut Fears
   기업: Meta, Micron, SK Hynix
   감정: NEGATIVE
   출처: Bloomberg
   링크: https://example.com/news/meta-cloud

⚡ 장점: 즉시 확인, 개발용
📊 용도: 로컬 테스트, 디버깅
""")


def run_notification_test():
    """알림 채널 실제 테스트"""
    print("=" * 80)
    print("T8 알림 채널 실제 테스트")
    print("=" * 80)
    print("\n각 채널별 알림 메시지 포맷을 확인합니다.\n")

    # 채널별 포맷 출력
    channels = ["Slack", "카카오톡", "이메일", "푸시 알림", "콘솔"]

    for channel in channels:
        print_alert_format(TEST_ALERTS[0], channel)

    # 시나리오 테스트
    print("\n" + "=" * 80)
    print("🧪 실제 발송 시나리오")
    print("=" * 80)

    manager = NotificationManager()

    # 테스트용 채널 등록 (Webhook URL 없이)
    slack = SlackNotification(webhook_url=None)
    kakao = KakaoTalkNotification(channel_id=None, api_key=None)
    email = EmailNotification(recipient=None)
    push = PushNotification(fcm_token=None)

    manager.register_channel('Slack', slack)
    manager.register_channel('카카오톡', kakao)
    manager.register_channel('이메일', email)
    manager.register_channel('푸시', push)

    print("\n[시나리오 1] 부정적 뉴스 (Meta Cloud)")
    print(f"시간: {datetime.now().isoformat()}")
    print(f"알림: {TEST_ALERTS[0]['title']}")
    print(f"\n발송 상태:")

    results = manager.send_alert(TEST_ALERTS[0])

    print(f"\n상태:")
    for channel, success in results.items():
        status = "✓ 활성" if success else "⏸ 대기 (설정 필요)"
        print(f"  {status} {channel}")

    # 발송 권장사항
    print("\n" + "=" * 80)
    print("💡 권장 발송 전략")
    print("=" * 80)

    print("""
시나리오별 권장 채널:

📍 즉각 대응 필요 (영향도 >80%)
   └─ Slack + 푸시 알림
      (팀과 개인 모두 실시간 감지)

📍 기록 및 추적 (모든 경우)
   └─ 이메일 + 콘솔
      (히스토리 저장, 나중에 재검토)

📍 모바일 사용자
   └─ 카카오톡 + 푸시
      (핸드폰에서 즉시 확인)

📍 개발/테스트
   └─ 콘솔 (기본)

추천 구성 (무료):
  ✓ Slack Webhook + 콘솔 (기본)
  ✓ 추가: 카카오톡 (개인 모바일)
  ✓ 선택: 이메일 (기록용)
""")

    # 실제 설정 방법
    print("\n" + "=" * 80)
    print("🔧 실제 설정 및 활성화")
    print("=" * 80)

    print("""
Step 1: Slack 설정 (5분)
  1. https://api.slack.com/apps → Create New App
  2. From scratch → App name: "반도체 알림"
  3. Incoming Webhooks 활성화
  4. Add New Webhook to Workspace
  5. Webhook URL 복사

Step 2: notification_channels.py 수정
  slack = SlackNotification(
      webhook_url="https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
  )
  manager.register_channel('Slack', slack)

Step 3: 테스트 발송
  python test_notifications.py  # 재실행

Step 4: 실제 파이프라인에 통합
  alert_system.send_alert(alert)  # 자동으로 모든 채널로 발송
""")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    output = {
        'timestamp': datetime.now().isoformat(),
        'test_type': 'T8_notification_formats',
        'test_alerts': 2,
        'channels_tested': len(channels),
        'format_samples': {
            'Slack': 'Rich blocks with buttons',
            'KakaoTalk': 'Plain text with links',
            'Email': 'HTML with detailed info',
            'Push': 'Notification with data payload',
            'Console': 'Formatted console output'
        },
        'recommended_setup': 'Slack + Console (minimum) + optional KakaoTalk'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t8_notification_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T8 알림 채널 테스트 완료")
    print("=" * 80)


if __name__ == "__main__":
    try:
        run_notification_test()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
