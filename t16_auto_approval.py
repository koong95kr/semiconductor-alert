#!/usr/bin/env python3
"""
T16. 스마트 자동 승인 & 성능 모니터링
신뢰도 기반으로 자동 온톨로지 확장 및 시스템 성능 추적
"""

import json
import os
from typing import Dict, List
from datetime import datetime, timedelta
from t15_confidence_feedback import ConfidenceFeedbackSystem
from t12_ontology_proposal_pipeline import OntologyProposalPipeline
from semiconductor_ontology import SemiconductorOntology


class SmartAutoApprovalEngine:
    """신뢰도 기반 자동 승인 및 성능 모니터링"""

    def __init__(self, ontology_path: str = "data/ontology.json"):
        """
        Args:
            ontology_path: 온톨로지 파일 경로
        """
        self.ontology = SemiconductorOntology(ontology_path)
        self.pipeline = OntologyProposalPipeline(self.ontology)
        self.confidence_system = ConfidenceFeedbackSystem()

        # 자동 승인 규칙
        self.auto_approval_rules = {
            'very_high': {
                'threshold': 0.85,  # >= 85%
                'action': 'auto_approve',
                'description': '매우 높은 신뢰도'
            },
            'high': {
                'threshold': 0.75,  # 75-85%
                'action': 'auto_approve_delayed',
                'delay_hours': 1,
                'description': '높은 신뢰도'
            },
            'medium': {
                'threshold': 0.60,  # 60-75%
                'action': 'require_validation',
                'description': '중간 신뢰도'
            },
            'low': {
                'threshold': 0.0,   # < 60%
                'action': 'filter',
                'description': '낮은 신뢰도'
            }
        }

        # 성능 메트릭
        self.performance_file = 'data/performance_metrics.json'
        self.metrics = self._load_metrics()

    def _load_metrics(self) -> Dict:
        """성능 메트릭 로드"""
        if not os.path.exists(self.performance_file):
            return {
                'total_proposals': 0,
                'auto_approved': 0,
                'user_approved': 0,
                'user_rejected': 0,
                'accuracy': 0.0,
                'rejection_rate': 0.0,
                'ontology_growth': 0,
                'timestamp': datetime.now().isoformat()
            }

        try:
            with open(self.performance_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️  메트릭 로드 실패: {e}")
            return {}

    def _save_metrics(self):
        """성능 메트릭 저장"""
        try:
            self.metrics['timestamp'] = datetime.now().isoformat()
            with open(self.performance_file, 'w', encoding='utf-8') as f:
                json.dump(self.metrics, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ 메트릭 저장 실패: {e}")

    def get_approval_action(self, confidence: float) -> Dict:
        """신뢰도에 따른 추천 액션"""
        rules = self.auto_approval_rules

        if confidence >= rules['very_high']['threshold']:
            return {
                'tier': 'very_high',
                'action': 'auto_approve',
                'confidence': confidence,
                'emoji': '🟢',
                'description': f"매우 높음 ({confidence:.0%}) - 자동 추가"
            }
        elif confidence >= rules['high']['threshold']:
            return {
                'tier': 'high',
                'action': 'auto_approve_delayed',
                'confidence': confidence,
                'emoji': '🟢',
                'description': f"높음 ({confidence:.0%}) - 1시간 후 자동 추가"
            }
        elif confidence >= rules['medium']['threshold']:
            return {
                'tier': 'medium',
                'action': 'require_validation',
                'confidence': confidence,
                'emoji': '🟡',
                'description': f"중간 ({confidence:.0%}) - 사용자 검증 필요"
            }
        else:
            return {
                'tier': 'low',
                'action': 'filter',
                'confidence': confidence,
                'emoji': '🔴',
                'description': f"낮음 ({confidence:.0%}) - 필터링"
            }

    def auto_approve_high_confidence(self, min_confidence: float = 0.85) -> Dict:
        """높은 신뢰도 제안 자동 승인"""
        approved_count = 0
        approved_proposals = []

        pending = self.pipeline.get_pending_proposals()

        for proposal in pending:
            confidence = proposal['node'].get('confidence', 0.65)

            if confidence >= min_confidence:
                try:
                    # 온톨로지에 추가
                    result = self.pipeline.approve_proposal(proposal['id'])

                    if result['status'] == 'success':
                        approved_count += 1
                        approved_proposals.append({
                            'name': proposal['node']['name'],
                            'confidence': confidence,
                            'edges_added': result['edges_added']
                        })

                        # 메트릭 업데이트
                        self.metrics['auto_approved'] += 1

                except Exception as e:
                    print(f"⚠️  자동 승인 실패: {proposal['node']['name']} - {e}")

        self._save_metrics()

        return {
            'status': 'success',
            'approved_count': approved_count,
            'approved_proposals': approved_proposals,
            'message': f"{approved_count}개 제안 자동 추가됨"
        }

    def categorize_proposals(self) -> Dict:
        """제안을 신뢰도 계층으로 분류"""
        pending = self.pipeline.get_pending_proposals()

        categories = {
            'very_high': [],    # >= 85%
            'high': [],         # 75-85%
            'medium': [],       # 60-75%
            'low': []          # < 60%
        }

        for proposal in pending:
            confidence = proposal['node'].get('confidence', 0.65)
            action_info = self.get_approval_action(confidence)
            tier = action_info['tier']

            categories[tier].append({
                'name': proposal['node']['name'],
                'type': proposal['node']['type'],
                'confidence': confidence,
                'action': action_info['action'],
                'id': proposal['id']
            })

        return categories

    def get_performance_insights(self) -> Dict:
        """성능 인사이트"""
        all_proposals = self.pipeline.get_all_proposals()
        approved = [p for p in all_proposals if p['status'] == 'approved']
        rejected = [p for p in all_proposals if p['status'] == 'rejected']

        total = len(all_proposals)
        auto_approved = self.metrics.get('auto_approved', 0)
        user_approved = len(approved) - auto_approved
        user_rejected = len(rejected)

        # 정확도 계산
        # (사용자 승인 + 자동 승인) / 총 제안
        accuracy = (len(approved) / total * 100) if total > 0 else 0

        # 거부율
        rejection_rate = (len(rejected) / total * 100) if total > 0 else 0

        # 온톨로지 성장률
        ontology_growth = len(approved)

        return {
            'total_proposals': total,
            'auto_approved': auto_approved,
            'user_approved': user_approved,
            'user_rejected': user_rejected,
            'approval_rate': accuracy,
            'rejection_rate': rejection_rate,
            'ontology_growth': ontology_growth,
            'avg_confidence': self.confidence_system.get_confidence_stats()['average'],
            'insights': [
                f"총 {total}개 제안 생성됨",
                f"자동 승인: {auto_approved}개 ({auto_approved/len(approved)*100:.0f}%)" if approved else "승인된 제안 없음",
                f"사용자 승인: {user_approved}개",
                f"사용자 거부: {user_rejected}개",
                f"온톨로지 성장: {ontology_growth}개 노드 추가"
            ]
        }

    def get_recommendations(self) -> Dict:
        """시스템 추천 및 제안"""
        categories = self.categorize_proposals()
        insights = self.get_performance_insights()

        recommendations = {
            'immediate_actions': [],
            'monitoring': [],
            'alerts': []
        }

        # 매우 높은 신뢰도: 자동 추가 추천
        if categories['very_high']:
            recommendations['immediate_actions'].append({
                'action': '자동 추가',
                'count': len(categories['very_high']),
                'items': [p['name'] for p in categories['very_high'][:3]],
                'message': f"{len(categories['very_high'])}개의 매우 높은 신뢰도 제안 (>= 85%)"
            })

        # 높은 신뢰도: 검증 추천
        if categories['high']:
            recommendations['monitoring'].append({
                'action': '사용자 검증 권장',
                'count': len(categories['high']),
                'items': [p['name'] for p in categories['high'][:3]],
                'message': f"{len(categories['high'])}개의 높은 신뢰도 제안 (75-85%)"
            })

        # 거부율 높음: 경고
        if insights['rejection_rate'] > 40:
            recommendations['alerts'].append({
                'level': 'warning',
                'message': f"거부율이 높습니다 ({insights['rejection_rate']:.0f}%). 신뢰도 기준을 조정하세요."
            })

        # 온톨로지 정체: 경고
        if insights['ontology_growth'] == 0 and insights['total_proposals'] > 5:
            recommendations['alerts'].append({
                'level': 'info',
                'message': "아직 온톨로지에 추가된 노드가 없습니다. 제안을 검증해보세요."
            })

        return recommendations

    def generate_report(self) -> str:
        """성능 보고서 생성"""
        insights = self.get_performance_insights()
        categories = self.categorize_proposals()

        report = f"""
╔════════════════════════════════════════════════════════════════╗
║                  T16 성능 모니터링 보고서                       ║
╚════════════════════════════════════════════════════════════════╝

📊 제안 통계
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  총 제안: {insights['total_proposals']}개
  └─ 자동 승인: {insights['auto_approved']}개
  └─ 사용자 승인: {insights['user_approved']}개
  └─ 사용자 거부: {insights['user_rejected']}개

📈 성능 지표
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  승인율: {insights['approval_rate']:.1f}%
  거부율: {insights['rejection_rate']:.1f}%
  평균 신뢰도: {insights['avg_confidence']:.0%}
  온톨로지 성장: {insights['ontology_growth']}개 노드

🎯 신뢰도별 분류
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  🟢 매우 높음 (>=85%): {len(categories['very_high'])}개
     {', '.join([p['name'] for p in categories['very_high'][:2]])}
     → 자동 추가 추천

  🟢 높음 (75-85%): {len(categories['high'])}개
     {', '.join([p['name'] for p in categories['high'][:2]])}
     → 사용자 검증 추천

  🟡 중간 (60-75%): {len(categories['medium'])}개
     → 선택적 검증

  🔴 낮음 (<60%): {len(categories['low'])}개
     → 필터링 권장

"""
        return report


def run_t16_demo():
    """T16 데모"""
    print("=" * 80)
    print("T16. 스마트 자동 승인 & 성능 모니터링")
    print("=" * 80)

    engine = SmartAutoApprovalEngine()

    # 보고서 생성
    print(engine.generate_report())

    # 추천사항
    print("\n💡 시스템 추천사항")
    print("━" * 80)
    recommendations = engine.get_recommendations()

    if recommendations['immediate_actions']:
        print("\n✅ 즉시 조치 사항:")
        for rec in recommendations['immediate_actions']:
            print(f"  • {rec['message']}")

    if recommendations['monitoring']:
        print("\n⚠️  모니터링 항목:")
        for rec in recommendations['monitoring']:
            print(f"  • {rec['message']}")

    if recommendations['alerts']:
        print("\n🔔 알림:")
        for alert in recommendations['alerts']:
            print(f"  • {alert['message']}")

    print("\n✅ T16 스마트 자동 승인 준비 완료")
    print("   대시보드 Tab 8에서 확인하세요!")


if __name__ == "__main__":
    run_t16_demo()
