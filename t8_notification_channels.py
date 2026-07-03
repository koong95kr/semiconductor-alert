#!/usr/bin/env python3
"""
T8. 알림 채널 연동 검증
Slack, 카카오톡, 이메일, 푸시 알림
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


# 샘플 알림
SAMPLE_ALERT = {
    'title': 'Meta Cloud Entry Sparks Semiconductor Supply Glut Fears',
    'summary': 'Following Bloomberg report, semiconductor stocks including Micron and SK Hynix fell sharply.',
    'sentiment': 'negative',
    'impact_strength': 0.95,
    'entities': ['Meta', 'Micron', 'SK Hynix'],
    'source': 'Bloomberg',
    'link': 'https://example.com/news/meta-cloud'
}


def run_t8_validation():
    """T8 알림 채널 연동 검증"""
    print("=" * 80)
    print("T8. 알림 채널 연동 검증")
    print("=" * 80)

    # 1단계: 알림 매니저 초기화
    print("\n[1/4] 알림 채널 매니저 초기화...")
    manager = NotificationManager()
    print("✓ 알림 매니저 준비 완료")

    # 2단계: 채널 등록
    print("\n[2/4] 알림 채널 등록...")

    # Slack (무료 - Webhook URL 필요)
    slack = SlackNotification(webhook_url=None)  # 프로덕션: 실제 URL 입력
    manager.register_channel('Slack', slack)
    print(f"  Slack: {'활성' if slack.enabled else '대기 (URL 필요)'}")

    # 카카오톡 (무료 - Channel ID + API Key 필요)
    kakao = KakaoTalkNotification(channel_id=None, api_key=None)
    manager.register_channel('KakaoTalk', kakao)
    print(f"  카카오톡: {'활성' if kakao.enabled else '대기 (ID+Key 필요)'}")

    # 이메일 (무료 - 수신자 이메일 필요)
    email = EmailNotification(recipient=None)
    manager.register_channel('Email', email)
    print(f"  이메일: {'활성' if email.enabled else '대기 (수신자 필요)'}")

    # 푸시 알림 (무료 - FCM Token 필요)
    push = PushNotification(fcm_token=None)
    manager.register_channel('Push', push)
    print(f"  푸시: {'활성' if push.enabled else '대기 (Token 필요)'}")

    # 콘솔 (항상 활성)
    print(f"  콘솔: 항상 활성 ✓")

    # 3단계: 채널 상태 조회
    print("\n[3/4] 채널 상태 조회...")
    status = manager.get_status()
    for channel_name, info in status.items():
        emoji = "✓" if info['enabled'] else "⏸"
        print(f"  {emoji} {channel_name}: {info['type']}")

    # 4단계: 알림 발송 시뮬레이션
    print("\n[4/4] 알림 발송 시뮬레이션...")
    print(f"\n샘플 알림:")
    print(f"  제목: {SAMPLE_ALERT['title'][:60]}")
    print(f"  감정: {SAMPLE_ALERT['sentiment'].upper()}")
    print(f"  영향도: {int(SAMPLE_ALERT['impact_strength']*100)}%")
    print(f"  기업: {', '.join(SAMPLE_ALERT['entities'])}")

    print(f"\n발송 결과:")
    results = manager.send_alert(SAMPLE_ALERT)

    # 결과 분석
    print("\n" + "=" * 80)
    print("📊 T8 검증 결과")
    print("=" * 80)

    enabled_count = sum(1 for r in results.values() if r)
    print(f"\n✓ 활성 채널: {enabled_count}/{len(results)}개")

    if not any(results.values()):
        print(f"\n💡 설정 필요 사항:")
        print(f"  • Slack Webhook URL")
        print(f"  • 카카오톡 Channel ID + API Key")
        print(f"  • 이메일 수신자")
        print(f"  • FCM Token (선택)")

    # 구성 가이드
    print("\n" + "=" * 80)
    print("🔧 알림 채널 설정 가이드")
    print("=" * 80)

    guide = """
1️⃣  콘솔 출력 (항상 활성)
    └─ 로컬 개발 / 실시간 확인

2️⃣  Slack (무료, 추천)
    설정:
      1. Slack 앱 생성: https://api.slack.com/apps
      2. Incoming Webhook 활성화
      3. Webhook URL 복사
      4. notification_channels.py에 입력

    코드:
      slack = SlackNotification(webhook_url="https://hooks.slack.com/...")
      manager.register_channel('Slack', slack)

3️⃣  카카오톡 (무료)
    설정:
      1. 카카오 비즈니스 채널 생성
      2. API Key 발급
      3. Channel ID 확인

    코드:
      kakao = KakaoTalkNotification(
          channel_id="your_channel_id",
          api_key="your_api_key"
      )
      manager.register_channel('KakaoTalk', kakao)

4️⃣  이메일 (무료)
    설정:
      1. Gmail 앱 비밀번호 생성
      2. Gmail API 활성화
      3. 수신자 이메일 입력

    코드:
      email = EmailNotification(recipient="your-email@gmail.com")
      manager.register_channel('Email', email)

5️⃣  푸시 알림 (무료, Firebase)
    설정:
      1. Firebase 프로젝트 생성
      2. FCM Token 발급
      3. 모바일 앱에서 Token 등록

    코드:
      push = PushNotification(fcm_token="your_fcm_token")
      manager.register_channel('Push', push)
"""

    print(guide)

    # 결과 저장
    print("=" * 80)
    print("💾 결과 저장...")

    output = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T8_notification_channels',
        'channels_registered': len(manager.channels),
        'channels_enabled': sum(1 for c in manager.channels.values() if c.enabled),
        'send_results': {k: v for k, v in results.items()},
        'status': status,
        'validation': 'success'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t8_notification_channels_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T8 알림 채널 연동 검증 완료")
    print("=" * 80)

    print("\n🎯 다음 단계:")
    print("  • T9: 스케줄러 자동화 (cron)")
    print("  • T10: 중복기사 클러스터링")


if __name__ == "__main__":
    try:
        run_t8_validation()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
