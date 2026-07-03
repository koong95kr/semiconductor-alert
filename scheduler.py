"""
T9. 스케줄러 자동화
APScheduler 기반 자동 뉴스 수집 및 알림 발송
"""

import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SchedulerManager:
    """스케줄러 관리"""

    def __init__(self, pipeline=None, notification_manager=None):
        self.pipeline = pipeline
        self.notification_manager = notification_manager
        self.scheduler = BackgroundScheduler()
        self.run_count = 0
        self.total_alerts = 0

    def run_collection_job(self):
        """뉴스 수집 및 알림 발송 작업"""
        self.run_count += 1
        run_id = f"Run-{self.run_count}"

        try:
            logger.info(f"[{run_id}] 뉴스 수집 시작...")

            if not self.pipeline:
                logger.info(f"[{run_id}] 파이프라인 없음 (시뮬레이션 모드)")
                return

            # 뉴스 수집 및 필터링
            news_items = self.pipeline.collect_and_filter_news()
            logger.info(f"[{run_id}] {len(news_items)}개 뉴스 수집")

            if not news_items:
                logger.info(f"[{run_id}] 알림할 뉴스 없음")
                return

            # 각 뉴스에 대해 알림 생성 및 발송
            for news in news_items:
                try:
                    # 점수 계산 및 알림 생성
                    alert = self.pipeline.create_alert(news)

                    if alert and self.notification_manager:
                        # 알림 발송
                        self.notification_manager.send_alert(alert)
                        self.total_alerts += 1
                        logger.info(f"[{run_id}] 알림 발송: {alert.get('title', 'Unknown')[:50]}")

                except Exception as e:
                    logger.error(f"[{run_id}] 뉴스 처리 실패: {e}")

            logger.info(f"[{run_id}] 수집 완료 (총 {self.total_alerts}개 알림 발송)")

        except Exception as e:
            logger.error(f"[{run_id}] 수집 오류: {e}")

    def start_scheduler(self):
        """스케줄러 시작 (한국 시간 기준)"""

        # 1. 매 시간 수집 (8:00 ~ 22:00 KST)
        # = US 마감(전날 21:30 ET) ~ 아시아 개장(당일 08:00 KST)
        self.scheduler.add_job(
            self.run_collection_job,
            CronTrigger(hour='8-22', minute=0),  # 8:00, 9:00, ..., 22:00
            id='hourly_collection',
            name='시간별 뉴스 수집 (8-22시)',
            replace_existing=True
        )

        # 2. 하루 시작 (8:00 KST) - 심화 분석
        self.scheduler.add_job(
            self.run_collection_job,
            CronTrigger(hour=8, minute=0),
            id='daily_deep_analysis',
            name='일일 심화 분석 (8:00)',
            replace_existing=True
        )

        # 3. 하루 종료 (22:00 KST) - 최종 확인
        self.scheduler.add_job(
            self.run_collection_job,
            CronTrigger(hour=22, minute=0),
            id='daily_final_check',
            name='일일 최종 확인 (22:00)',
            replace_existing=True
        )

        self.scheduler.start()
        logger.info("스케줄러 시작")

    def stop_scheduler(self):
        """스케줄러 중지"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("스케줄러 중지")

    def get_status(self):
        """스케줄러 상태 조회"""
        return {
            'running': self.scheduler.running,
            'jobs': [
                {
                    'id': job.id,
                    'name': job.name,
                    'trigger': str(job.trigger),
                    'next_run': job.next_run_time.isoformat() if job.next_run_time else None
                }
                for job in self.scheduler.get_jobs()
            ],
            'run_count': self.run_count,
            'total_alerts': self.total_alerts
        }


def create_scheduler(pipeline, notification_manager):
    """스케줄러 생성"""
    return SchedulerManager(pipeline, notification_manager)
