#!/usr/bin/env python3
"""
T13. 실시간 자동 수집 스케줄러
정기적으로 뉴스를 수집하고 온톨로지 제안을 자동 생성
"""

import os
import json
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from semiconductor_ontology import SemiconductorOntology
from semiconductor_news_alert import NewsAlert
from t12_ontology_proposal_pipeline import OntologyProposalPipeline

# 로깅 설정
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AutoCollectionScheduler:
    """자동 뉴스 수집 및 온톨로지 확장 스케줄러"""

    def __init__(self, interval_minutes: int = 60):
        """
        Args:
            interval_minutes: 수집 주기 (기본값: 60분)
        """
        self.interval_minutes = interval_minutes
        self.scheduler = BackgroundScheduler()
        self.ontology = None
        self.news_alert = None
        self.pipeline = None
        self.job_id = None

        # 상태 추적
        self.collection_history = {
            'total_runs': 0,
            'last_run': None,
            'articles_collected': 0,
            'proposals_generated': 0,
            'errors': 0
        }

        self._load_history()

    def _load_history(self):
        """이전 실행 기록 로드"""
        try:
            if os.path.exists('data/scheduler_history.json'):
                with open('data/scheduler_history.json', 'r', encoding='utf-8') as f:
                    self.collection_history = json.load(f)
                logger.info(f"📊 이전 실행 기록 로드: {self.collection_history['total_runs']}회")
        except Exception as e:
            logger.warning(f"⚠️  기록 로드 실패: {e}")

    def _save_history(self):
        """실행 기록 저장"""
        try:
            with open('data/scheduler_history.json', 'w', encoding='utf-8') as f:
                json.dump(self.collection_history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"❌ 기록 저장 실패: {e}")

    def initialize(self) -> bool:
        """스케줄러 초기화"""
        logger.info("=" * 80)
        logger.info("🚀 스케줄러 초기화...")
        logger.info("=" * 80)

        try:
            # 온톨로지 로드
            logger.info("\n[1/3] 온톨로지 로드...")
            self.ontology = SemiconductorOntology("data/ontology.json")
            logger.info(f"✓ {len(self.ontology.nodes_by_id)}개 노드 로드")

            # NewsAlert 초기화
            logger.info("[2/3] NewsAlert 초기화...")
            api_key = os.getenv('ANTHROPIC_API_KEY')
            self.news_alert = NewsAlert(self.ontology, api_key=api_key)
            logger.info("✓ NewsAlert 준비 완료")

            # OntologyProposalPipeline 초기화
            logger.info("[3/3] OntologyProposalPipeline 초기화...")
            self.pipeline = OntologyProposalPipeline(self.ontology)
            logger.info("✓ 파이프라인 준비 완료")

            logger.info("\n✅ 스케줄러 초기화 완료")
            return True

        except Exception as e:
            logger.error(f"❌ 초기화 실패: {e}")
            return False

    def collect_and_generate_proposals(self):
        """주기적 작업: 뉴스 수집 + 제안 생성"""
        logger.info("\n" + "=" * 80)
        logger.info(f"🔄 자동 수집 시작 (#{self.collection_history['total_runs'] + 1})")
        logger.info("=" * 80)

        try:
            self.collection_history['total_runs'] += 1

            # 1단계: 뉴스 수집
            logger.info("\n[1/3] RSS 뉴스 수집...")

            # RSS 피드 목록
            feed_urls = [
                'https://feeds.bloomberg.com/markets/news/rss.xml',
                'https://feeds.cnbc.com/id/100003114/rss.xml',
                'https://feeds.reuters.com/reuters/technologyNews',
                'https://seekingalpha.com/feed.xml',
                'https://news.google.com/rss/search?q=semiconductor+OR+AI+chip&hl=en-US&gl=US&ceid=US:en'
            ]

            try:
                news_items = self.news_alert.fetch_rss_feeds(feed_urls)
                if news_items:
                    logger.info(f"✓ {len(news_items)}개 뉴스 수집")
                    self.collection_history['articles_collected'] += len(news_items)
                else:
                    logger.warning("⚠️  RSS 수집 실패, 테스트 데이터 사용")
                    news_items = self._get_test_articles()
            except Exception as e:
                logger.warning(f"⚠️  RSS 수집 오류: {e}, 테스트 데이터 사용")
                news_items = self._get_test_articles()

            # 2단계: 온톨로지 필터링
            logger.info("\n[2/3] 온톨로지 필터링...")
            filtered = self.news_alert.filter_by_ontology(news_items)
            logger.info(f"✓ {len(filtered)}/{len(news_items)} 관련 뉴스")

            # 3단계: 자동 제안 생성 (T12)
            logger.info("\n[3/3] 자동 온톨로지 확장 (T12)...")
            proposals_added = self.pipeline.extract_proposals_from_articles(filtered)
            logger.info(f"✓ {proposals_added}개 새로운 제안 생성")

            self.collection_history['proposals_generated'] += proposals_added

            # 제안 목록 출력
            pending = self.pipeline.get_pending_proposals()
            if pending:
                logger.info(f"\n  📋 대기 중인 제안:")
                for i, proposal in enumerate(pending[-3:], 1):  # 최근 3개만
                    logger.info(
                        f"    {i}. {proposal['node']['name']} "
                        f"({proposal['node']['type']}) - "
                        f"{proposal['node']['confidence']:.0%}"
                    )

            self.collection_history['last_run'] = datetime.now().isoformat()
            self._save_history()

            logger.info("\n✅ 자동 수집 완료")

        except Exception as e:
            logger.error(f"❌ 오류: {e}")
            self.collection_history['errors'] += 1
            self._save_history()

    def _get_test_articles(self):
        """테스트 데이터"""
        return [
            {
                'title': 'CoreWeave Expands AI Infrastructure Globally',
                'source': 'VentureBeat',
                'link': 'https://example.com/test1',
                'published': datetime.now().isoformat(),
                'summary': 'CoreWeave launches new GPU cloud services'
            },
            {
                'title': 'NVIDIA Announces New Blackwell GPU Architecture',
                'source': 'TechCrunch',
                'link': 'https://example.com/test2',
                'published': datetime.now().isoformat(),
                'summary': 'Next generation AI accelerator released'
            }
        ]

    def start(self):
        """스케줄러 시작"""
        if not self.initialize():
            logger.error("❌ 초기화 실패, 스케줄러 시작 불가")
            return False

        # 스케줄 등록
        self.job_id = self.scheduler.add_job(
            self.collect_and_generate_proposals,
            trigger=IntervalTrigger(minutes=self.interval_minutes),
            id='auto_collection',
            name='자동 뉴스 수집 및 제안 생성',
            coalesce=True,
            max_instances=1
        )

        self.scheduler.start()

        # 다른 프로세스(대시보드)에서도 실행 상태를 판단할 수 있도록 기록
        self.collection_history['interval_minutes'] = self.interval_minutes
        self.collection_history['started_at'] = datetime.now().isoformat()
        self._save_history()

        logger.info("\n" + "=" * 80)
        logger.info("✅ 스케줄러 시작됨")
        logger.info("=" * 80)
        logger.info(f"\n⏰ 주기: 매 {self.interval_minutes}분마다")
        logger.info("📍 로그 위치: logs/scheduler.log")
        logger.info("🌐 대시보드: http://localhost:8501 (탭 5: ⏳ 자동 제안)")
        logger.info("\n'Ctrl+C'를 눌러 스케줄러 중지\n")

        # 메인 스레드 유지
        try:
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("\n\n🛑 스케줄러 중지...")
            self.stop()

    def stop(self):
        """스케줄러 중지"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("✅ 스케줄러 중지됨")

            # 최종 통계 출력
            logger.info("\n" + "=" * 80)
            logger.info("📊 최종 통계")
            logger.info("=" * 80)
            logger.info(f"  총 실행: {self.collection_history['total_runs']}회")
            logger.info(f"  수집된 기사: {self.collection_history['articles_collected']}개")
            logger.info(f"  생성된 제안: {self.collection_history['proposals_generated']}개")
            logger.info(f"  오류: {self.collection_history['errors']}회")
            logger.info(f"  마지막 실행: {self.collection_history['last_run']}")

    def get_status(self) -> dict:
        """현재 상태 반환 (대시보드용)

        스케줄러는 보통 별도 프로세스(`python t13_scheduler.py`)에서 실행되고,
        대시보드는 자체 인스턴스를 새로 생성해 조회하므로 `self.scheduler.running`은
        같은 프로세스에서 시작한 경우가 아니면 항상 False다. 따라서 기록 파일의
        최근 활동 시각(마지막 실행/시작 시각)이 주기 대비 충분히 최근이면
        실행 중으로 간주한다.
        """
        pending = self.pipeline.get_pending_proposals() if self.pipeline else []
        all_proposals = self.pipeline.get_all_proposals() if self.pipeline else []

        interval = self.collection_history.get('interval_minutes', self.interval_minutes)

        if self.scheduler and self.scheduler.running:
            is_running = True
        else:
            reference_times = [
                self.collection_history.get('last_run'),
                self.collection_history.get('started_at'),
            ]
            timestamps = [datetime.fromisoformat(t) for t in reference_times if t]
            if timestamps:
                elapsed_minutes = (datetime.now() - max(timestamps)).total_seconds() / 60
                is_running = elapsed_minutes <= (interval * 2 + 2)
            else:
                is_running = False

        return {
            'running': is_running,
            'interval_minutes': interval,
            'total_runs': self.collection_history['total_runs'],
            'articles_collected': self.collection_history['articles_collected'],
            'proposals_generated': self.collection_history['proposals_generated'],
            'errors': self.collection_history['errors'],
            'last_run': self.collection_history['last_run'],
            'pending_proposals': len(pending),
            'all_proposals': len(all_proposals),
            'ontology_nodes': len(self.ontology.nodes_by_id) if self.ontology else 0
        }


# 전역 스케줄러 인스턴스
_scheduler_instance = None


def get_scheduler(interval_minutes: int = 60) -> AutoCollectionScheduler:
    """스케줄러 싱글톤 인스턴스 반환

    대시보드처럼 `start()`를 호출하지 않고 상태 조회/수동 실행만 하는
    호출자를 위해, 생성 시점에 `initialize()`를 수행해 ontology/news_alert/
    pipeline을 준비해둔다. 이게 없으면 `collect_and_generate_proposals()`를
    직접 호출했을 때 전부 None이라 NoneType 오류가 난다.
    """
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = AutoCollectionScheduler(interval_minutes)
        _scheduler_instance.initialize()
    return _scheduler_instance


if __name__ == "__main__":
    import sys

    # 명령줄 옵션
    interval = 60  # 기본값: 60분

    if len(sys.argv) > 1:
        try:
            interval = int(sys.argv[1])
        except ValueError:
            print(f"❌ 잘못된 간격: {sys.argv[1]}")
            sys.exit(1)

    scheduler = AutoCollectionScheduler(interval_minutes=interval)
    scheduler.start()
