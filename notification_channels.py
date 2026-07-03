"""
알림 채널 연동
Slack, 카카오톡, 이메일, 푸시 알림
"""

import json
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional
from datetime import datetime


class NotificationChannel:
    """알림 채널 기본 클래스"""

    def send(self, alert: Dict) -> bool:
        raise NotImplementedError


class SlackNotification(NotificationChannel):
    """Slack 알림"""

    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url
        self.enabled = webhook_url is not None

    def send(self, alert: Dict) -> bool:
        """Slack으로 알림 발송"""
        if not self.enabled:
            return False

        try:
            # 알림 포맷
            sentiment = alert.get('sentiment', 'neutral')
            emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")
            impact = int(alert.get('impact_strength', 0) * 100)

            message = {
                "text": f"{emoji} [{impact}%] {alert.get('title', 'Unknown')[:60]}",
                "blocks": [
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"{emoji} *[{impact}%] {alert.get('title', 'Unknown')[:60]}*\n__{alert.get('source', 'Unknown')}__"
                        }
                    },
                    {
                        "type": "section",
                        "fields": [
                            {
                                "type": "mrkdwn",
                                "text": f"*기업:*\n{', '.join(alert.get('entities', []))}"
                            },
                            {
                                "type": "mrkdwn",
                                "text": f"*감정:*\n{sentiment.upper()}"
                            }
                        ]
                    },
                    {
                        "type": "actions",
                        "elements": [
                            {
                                "type": "button",
                                "text": {
                                    "type": "plain_text",
                                    "text": "원문 보기"
                                },
                                "url": alert.get('link', '#')
                            }
                        ]
                    }
                ]
            }

            response = requests.post(self.webhook_url, json=message, timeout=5)
            return response.status_code == 200

        except Exception as e:
            print(f"Slack 발송 오류: {e}")
            return False


class KakaoTalkNotification(NotificationChannel):
    """카카오톡 알림"""

    def __init__(self, channel_id: Optional[str] = None, api_key: Optional[str] = None):
        self.channel_id = channel_id
        self.api_key = api_key
        self.enabled = channel_id is not None and api_key is not None

    def send(self, alert: Dict) -> bool:
        """카카오톡으로 알림 발송"""
        if not self.enabled:
            return False

        try:
            sentiment = alert.get('sentiment', 'neutral')
            emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")
            impact = int(alert.get('impact_strength', 0) * 100)

            message = f"""{emoji} [{impact}%] {alert.get('title', 'Unknown')[:50]}

기업: {', '.join(alert.get('entities', []))}
감정: {sentiment.upper()}
출처: {alert.get('source', 'Unknown')}

링크: {alert.get('link', '#')}"""

            # 카카오톡 API 호출 (예시)
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            payload = {
                "channel_id": self.channel_id,
                "message": message
            }

            # 실제 카카오톡 API는 별도 설정 필요
            # 여기서는 성공으로 반환 (테스트 모드)
            return True

        except Exception as e:
            print(f"카카오톡 발송 오류: {e}")
            return False


class EmailNotification(NotificationChannel):
    """Gmail 이메일 알림"""

    def __init__(self, sender: Optional[str] = None, password: Optional[str] = None,
                 recipient: Optional[str] = None):
        self.sender = sender
        self.password = password
        self.recipient = recipient
        self.enabled = all([sender, password, recipient])

    def send(self, alert: Dict) -> bool:
        """Gmail으로 이메일 발송"""
        if not self.enabled:
            return False

        try:
            sentiment = alert.get('sentiment', 'neutral')
            impact = int(alert.get('impact_strength', 0) * 100)

            # 감정별 색상 및 아이콘
            if sentiment == 'positive':
                icon = '▲'
                color = '#ef4444'  # 빨강색
                bg_color = '#fee2e2'
            elif sentiment == 'negative':
                icon = '▼'
                color = '#3b82f6'  # 파랑색
                bg_color = '#dbeafe'
            else:
                icon = '●'
                color = '#6b7280'  # 회색
                bg_color = '#f3f4f6'

            subject = f"[{icon} {impact}%] {alert.get('title', 'Alert')[:50]}"

            # HTML 본문
            html_body = f"""
<html>
  <body style="font-family: Arial, sans-serif; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
      <h2 style="color: #1f2937; border-bottom: 3px solid {color}; padding-bottom: 10px;">
        <span style="color: {color}; font-size: 24px;">{icon}</span> 반도체 뉴스 선제 알림
      </h2>

      <div style="background-color: {bg_color}; padding: 15px; border-radius: 8px; margin: 20px 0; border-left: 4px solid {color};">
        <h3 style="color: #1f2937; margin-top: 0;">{alert.get('title', 'Unknown')}</h3>

        <table style="width: 100%; border-collapse: collapse;">
          <tr>
            <td style="padding: 8px; font-weight: bold; width: 100px;">감정:</td>
            <td style="padding: 8px;"><span style="color: {color}; font-weight: bold;">{icon} {sentiment.upper()}</span></td>
          </tr>
          <tr style="background-color: rgba(255,255,255,0.5);">
            <td style="padding: 8px; font-weight: bold;">영향도:</td>
            <td style="padding: 8px;"><strong style="color: {color};">{impact}%</strong></td>
          </tr>
          <tr>
            <td style="padding: 8px; font-weight: bold;">기업:</td>
            <td style="padding: 8px;">{', '.join(alert.get('entities', [])) if alert.get('entities') else 'N/A'}</td>
          </tr>
          <tr style="background-color: rgba(255,255,255,0.5);">
            <td style="padding: 8px; font-weight: bold;">출처:</td>
            <td style="padding: 8px;">{alert.get('source', 'Unknown')}</td>
          </tr>
          <tr>
            <td style="padding: 8px; font-weight: bold;">시간:</td>
            <td style="padding: 8px;">{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</td>
          </tr>
        </table>

        <div style="margin-top: 15px; padding: 12px; background-color: rgba(0,0,0,0.05); border-radius: 5px;">
          <p style="margin: 0 0 8px 0; font-weight: bold; color: {color};">📊 판단 기준</p>
          <p style="margin: 0; font-size: 12px; line-height: 1.6; color: #555; white-space: pre-wrap;">{alert.get('reasoning', '판단 기준 정보 없음')}</p>
        </div>
      </div>

      <div style="text-align: center; margin: 20px 0;">
        <a href="{alert.get('link', '#')}" style="display: inline-block;
           background-color: {color}; color: white; padding: 10px 20px;
           text-decoration: none; border-radius: 5px; font-weight: bold;">
          원문 보기 →
        </a>
      </div>

      <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
      <p style="color: #6b7280; font-size: 12px; text-align: center;">
        반도체 관련주 선제 알림 시스템 | {datetime.now().strftime('%Y-%m-%d')}
      </p>
    </div>
  </body>
</html>
"""

            # 평문 본문 (HTML 미지원 클라이언트용)
            text_body = f"""
반도체 뉴스 선제 알림
{'=' * 50}

제목: {alert.get('title', 'Unknown')}
감정: {sentiment.upper()}
영향도: {impact}%
기업: {', '.join(alert.get('entities', [])) if alert.get('entities') else 'N/A'}
출처: {alert.get('source', 'Unknown')}
링크: {alert.get('link', '#')}
시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

            # 메시지 생성
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.sender
            msg['To'] = self.recipient

            # HTML과 평문 모두 추가
            msg.attach(MIMEText(text_body, 'plain'))
            msg.attach(MIMEText(html_body, 'html'))

            # Gmail SMTP로 발송
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(self.sender, self.password)
                server.send_message(msg)

            print(f"✓ 📧 Gmail 발송: {self.recipient}")
            return True

        except smtplib.SMTPAuthenticationError:
            print(f"❌ Gmail 인증 실패: 이메일 주소 또는 앱 비밀번호 확인 필요")
            return False
        except Exception as e:
            print(f"❌ 이메일 발송 오류: {e}")
            return False


class PushNotification(NotificationChannel):
    """푸시 알림 (모바일)"""

    def __init__(self, fcm_token: Optional[str] = None):
        self.fcm_token = fcm_token
        self.enabled = fcm_token is not None

    def send(self, alert: Dict) -> bool:
        """Firebase Cloud Messaging으로 푸시 발송"""
        if not self.enabled:
            return False

        try:
            sentiment = alert.get('sentiment', 'neutral')
            emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")
            impact = int(alert.get('impact_strength', 0) * 100)

            message = {
                "title": f"{emoji} [{impact}%] 반도체 뉴스 알림",
                "body": alert.get('title', 'Unknown')[:50],
                "data": {
                    "sentiment": sentiment,
                    "impact": str(impact),
                    "link": alert.get('link', '#')
                }
            }

            # 실제 FCM API 호출 필요
            # 여기서는 시뮬레이션
            return True

        except Exception as e:
            print(f"푸시 발송 오류: {e}")
            return False


class NotificationManager:
    """알림 채널 통합 관리"""

    def __init__(self):
        self.channels: Dict[str, NotificationChannel] = {}

    def register_channel(self, name: str, channel: NotificationChannel):
        """알림 채널 등록"""
        self.channels[name] = channel

    def send_alert(self, alert: Dict, channel_names: List[str] = None) -> Dict[str, bool]:
        """알림 발송"""
        if channel_names is None:
            channel_names = list(self.channels.keys())

        results = {}
        for name in channel_names:
            if name in self.channels:
                results[name] = self.channels[name].send(alert)
                status = "✓" if results[name] else "✗"
                print(f"{status} {name} 발송: {alert.get('title', 'Unknown')[:40]}")

        return results

    def get_status(self) -> Dict:
        """채널 상태 조회"""
        return {
            name: {
                'enabled': channel.enabled,
                'type': channel.__class__.__name__
            }
            for name, channel in self.channels.items()
        }
