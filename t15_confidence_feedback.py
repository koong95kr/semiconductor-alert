#!/usr/bin/env python3
"""
T15. 신뢰도 피드백 시스템
사용자의 승인/거부를 통해 제안의 신뢰도를 학습하고 개선
"""

import json
import os
from typing import Dict, Optional
from datetime import datetime


class ConfidenceFeedbackSystem:
    """제안 신뢰도 관리 및 학습"""

    def __init__(self, proposals_file: str = 'data/proposals.json'):
        """
        Args:
            proposals_file: 제안 저장 파일 경로
        """
        self.proposals_file = proposals_file
        self.proposals = self._load_proposals()

        # 신뢰도 조정 규칙
        self.adjustment_rules = {
            'approve': {
                'delta': 0.10,  # +10%
                'message': '신뢰도 증가'
            },
            'reject': {
                'delta': -0.20,  # -20%
                'message': '신뢰도 감소'
            },
            'custom': {
                'delta': None,   # 사용자 지정
                'message': '사용자 지정 신뢰도'
            }
        }

        # 신뢰도 범위 (0.0 ~ 1.0)
        self.min_confidence = 0.0
        self.max_confidence = 1.0
        self.filter_threshold = 0.65  # 표시 기준값

    def _load_proposals(self) -> list:
        """제안 로드"""
        if not os.path.exists(self.proposals_file):
            return []

        try:
            with open(self.proposals_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️  제안 로드 실패: {e}")
            return []

    def _save_proposals(self):
        """제안 저장"""
        try:
            with open(self.proposals_file, 'w', encoding='utf-8') as f:
                json.dump(self.proposals, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ 제안 저장 실패: {e}")

    def get_proposal(self, proposal_id: str) -> Optional[Dict]:
        """제안 조회"""
        return next(
            (p for p in self.proposals if p['id'] == proposal_id),
            None
        )

    def update_confidence(self, proposal_id: str, action: str,
                         custom_confidence: float = None,
                         feedback_reason: str = '') -> Dict:
        """
        신뢰도 업데이트

        Args:
            proposal_id: 제안 ID
            action: 'approve', 'reject', 'custom'
            custom_confidence: 커스텀 신뢰도 (0.0~1.0)
            feedback_reason: 피드백 이유

        Returns:
            {'status': 'success', 'old_confidence': 0.65, 'new_confidence': 0.75, ...}
        """
        proposal = self.get_proposal(proposal_id)
        if not proposal:
            return {'status': 'error', 'message': 'Proposal not found'}

        old_confidence = proposal['node'].get('confidence', 0.65)

        # 신뢰도 계산
        if action == 'custom':
            if custom_confidence is None:
                return {'status': 'error', 'message': 'custom_confidence required'}
            new_confidence = max(self.min_confidence,
                               min(self.max_confidence, custom_confidence))
        else:
            delta = self.adjustment_rules[action]['delta']
            new_confidence = old_confidence + delta
            new_confidence = max(self.min_confidence,
                               min(self.max_confidence, new_confidence))

        # 제안 업데이트
        proposal['node']['confidence'] = new_confidence
        proposal['feedback'] = {
            'action': action,
            'old_confidence': old_confidence,
            'new_confidence': new_confidence,
            'reason': feedback_reason,
            'timestamp': datetime.now().isoformat()
        }

        self._save_proposals()

        return {
            'status': 'success',
            'proposal_id': proposal_id,
            'node_name': proposal['node']['name'],
            'old_confidence': old_confidence,
            'new_confidence': new_confidence,
            'change': new_confidence - old_confidence,
            'action': action,
            'message': f"{proposal['node']['name']} 신뢰도: {old_confidence:.0%} → {new_confidence:.0%}"
        }

    def get_confidence_stats(self) -> Dict:
        """신뢰도 통계"""
        if not self.proposals:
            return {
                'total': 0,
                'average': 0.0,
                'high': 0,      # >= 0.70
                'medium': 0,    # 0.50 ~ 0.70
                'low': 0        # < 0.50
            }

        confidences = [p['node'].get('confidence', 0.65) for p in self.proposals]
        avg_confidence = sum(confidences) / len(confidences)

        high = sum(1 for c in confidences if c >= 0.70)
        medium = sum(1 for c in confidences if 0.50 <= c < 0.70)
        low = sum(1 for c in confidences if c < 0.50)

        return {
            'total': len(confidences),
            'average': avg_confidence,
            'high': high,
            'medium': medium,
            'low': low,
            'threshold': self.filter_threshold
        }

    def get_proposals_by_confidence(self, min_confidence: float = None) -> list:
        """신뢰도 기준으로 제안 필터"""
        threshold = min_confidence or self.filter_threshold

        return [
            p for p in self.proposals
            if p['node'].get('confidence', 0.65) >= threshold
        ]

    def get_feedback_history(self, proposal_id: str = None) -> list:
        """피드백 이력 조회"""
        if proposal_id:
            proposal = self.get_proposal(proposal_id)
            if proposal and 'feedback' in proposal:
                return [proposal['feedback']]
            return []

        # 모든 피드백
        feedbacks = []
        for proposal in self.proposals:
            if 'feedback' in proposal:
                feedback = proposal['feedback'].copy()
                feedback['proposal_name'] = proposal['node']['name']
                feedback['proposal_id'] = proposal['id']
                feedbacks.append(feedback)

        return sorted(feedbacks, key=lambda x: x['timestamp'], reverse=True)

    def bulk_adjust_confidence(self, delta: float) -> Dict:
        """일괄 신뢰도 조정"""
        adjusted_count = 0

        for proposal in self.proposals:
            old_conf = proposal['node'].get('confidence', 0.65)
            new_conf = max(self.min_confidence,
                          min(self.max_confidence, old_conf + delta))
            proposal['node']['confidence'] = new_conf
            adjusted_count += 1

        self._save_proposals()

        return {
            'status': 'success',
            'count': adjusted_count,
            'delta': delta,
            'message': f"{adjusted_count}개 제안의 신뢰도를 {delta:+.0%} 조정했습니다"
        }

    def reset_confidence(self, proposal_id: str) -> Dict:
        """신뢰도 초기화"""
        proposal = self.get_proposal(proposal_id)
        if not proposal:
            return {'status': 'error', 'message': 'Proposal not found'}

        old_conf = proposal['node'].get('confidence', 0.65)
        proposal['node']['confidence'] = 0.65  # 기본값

        self._save_proposals()

        return {
            'status': 'success',
            'message': f"{proposal['node']['name']} 신뢰도 초기화: {old_conf:.0%} → 65%"
        }


def run_t15_demo():
    """T15 신뢰도 시스템 데모"""
    print("=" * 80)
    print("T15. 신뢰도 피드백 시스템")
    print("=" * 80)

    system = ConfidenceFeedbackSystem()

    # 초기 통계
    print("\n[1] 초기 상태:")
    stats = system.get_confidence_stats()
    print(f"  총 제안: {stats['total']}개")
    print(f"  평균 신뢰도: {stats['average']:.0%}")
    print(f"  높음(≥70%): {stats['high']}개 | 중간(50-70%): {stats['medium']}개 | 낮음(<50%): {stats['low']}개")

    if system.proposals:
        first_proposal = system.proposals[0]
        proposal_id = first_proposal['id']
        proposal_name = first_proposal['node']['name']

        # 승인하기
        print(f"\n[2] '{proposal_name}' 승인:")
        result = system.update_confidence(proposal_id, 'approve', feedback_reason="양질의 후보")
        print(f"  ✅ {result['message']}")

        # 커스텀 신뢰도
        if len(system.proposals) > 1:
            second_proposal = system.proposals[1]
            print(f"\n[3] '{second_proposal['node']['name']}' 신뢰도 조정 (80%):")
            result = system.update_confidence(
                second_proposal['id'],
                'custom',
                custom_confidence=0.80,
                feedback_reason="높은 관련성"
            )
            print(f"  ⚙️  {result['message']}")

        # 최종 통계
        print("\n[4] 업데이트 후:")
        stats = system.get_confidence_stats()
        print(f"  평균 신뢰도: {stats['average']:.0%}")
        print(f"  높음(≥70%): {stats['high']}개 | 중간(50-70%): {stats['medium']}개 | 낮음(<50%): {stats['low']}개")

        # 피드백 이력
        print("\n[5] 피드백 이력:")
        feedbacks = system.get_feedback_history()
        for i, fb in enumerate(feedbacks[:3], 1):
            print(f"  {i}. {fb.get('proposal_name', 'N/A')} - {fb['action'].upper()}")
            print(f"     {fb['old_confidence']:.0%} → {fb['new_confidence']:.0%} ({fb.get('reason', 'N/A')})")

    print("\n✅ T15 신뢰도 시스템 준비 완료")
    print("   대시보드 Tab 5에서 [✅ 추가] / [❌ 거부] 버튼으로 신뢰도 학습!")


if __name__ == "__main__":
    run_t15_demo()
