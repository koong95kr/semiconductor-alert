"""
피드백 루프 — 예측과 실제 시장 반응 비교 및 가중치 보정
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pathlib import Path


class FeedbackLogger:
    """피드백 로그 관리"""

    def __init__(self, log_path: str = "data/feedback_log.json"):
        self.log_path = log_path
        self.logs = []
        self._load_logs()

    def _load_logs(self):
        """기존 피드백 로그 로드"""
        try:
            if Path(self.log_path).exists():
                with open(self.log_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.logs = data.get('logs', [])
        except Exception as e:
            print(f"Warning: Could not load feedback logs: {e}")

    def record_prediction(self, alert_id: str, news: Dict, prediction: Dict) -> str:
        """
        알림 발송 시 예측 기록

        Args:
            alert_id: 알림 ID
            news: 뉴스 정보
            prediction: 예측 (방향, 강도, 대상 기업 등)

        Returns:
            피드백 ID
        """
        feedback_id = f"{alert_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        log_entry = {
            'feedback_id': feedback_id,
            'alert_id': alert_id,
            'prediction_date': datetime.now().isoformat(),
            'news': {
                'title': news.get('title', ''),
                'sentiment': news.get('sentiment', ''),
                'impact_strength': news.get('impact_strength', 0)
            },
            'prediction': prediction,
            'actual_reaction': None,  # 나중에 입력
            'd0': None,  # 당일
            'd3': None,  # 3거래일
            'd10': None,  # 10거래일
            'evaluation': None  # 평가 결과
        }

        self.logs.append(log_entry)
        self._save_logs()

        return feedback_id

    def record_actual_reaction(
        self,
        feedback_id: str,
        d0_change: float,
        d3_change: Optional[float] = None,
        d10_change: Optional[float] = None
    ) -> bool:
        """
        실제 시장 반응 기록 (D0, D3, D10)

        Args:
            feedback_id: 피드백 ID
            d0_change: 당일 변동률 (%)
            d3_change: 3거래일 변동률 (%)
            d10_change: 10거래일 변동률 (%)

        Returns:
            성공 여부
        """
        for log in self.logs:
            if log['feedback_id'] == feedback_id:
                log['actual_reaction'] = {
                    'company': 'representative',
                    'd0': d0_change,
                    'd3': d3_change,
                    'd10': d10_change,
                    'record_date': datetime.now().isoformat()
                }
                log['d0'] = d0_change
                log['d3'] = d3_change
                log['d10'] = d10_change
                self._save_logs()
                return True

        return False

    def evaluate_prediction(self, feedback_id: str) -> Dict:
        """
        예측 평가 (정확도 계산)

        Args:
            feedback_id: 피드백 ID

        Returns:
            평가 결과 딕셔너리
        """
        for log in self.logs:
            if log['feedback_id'] == feedback_id:
                if not log['actual_reaction']:
                    return {'error': 'No actual reaction recorded'}

                pred = log['prediction']
                actual = log['actual_reaction']

                # 방향 확인 (sentiment)
                pred_sentiment = pred.get('sentiment', 'neutral')
                actual_d0 = actual.get('d0', 0)

                # 방향 일치도
                direction_match = False
                if pred_sentiment == 'negative' and actual_d0 < 0:
                    direction_match = True
                elif pred_sentiment == 'positive' and actual_d0 > 0:
                    direction_match = True
                elif pred_sentiment == 'neutral' and abs(actual_d0) < 1:
                    direction_match = True

                # 강도 비교
                pred_strength = pred.get('impact_strength', 0.5)
                actual_strength = abs(actual_d0) / 10  # 10%를 1.0으로 정규화

                strength_ratio = actual_strength / max(0.01, pred_strength)

                evaluation = {
                    'direction_match': direction_match,
                    'actual_strength': actual_strength,
                    'predicted_strength': pred_strength,
                    'strength_ratio': strength_ratio,
                    'accuracy_score': self._calculate_accuracy(
                        direction_match, strength_ratio
                    ),
                    'adjustment': self._get_weight_adjustment(
                        direction_match, strength_ratio
                    )
                }

                log['evaluation'] = evaluation
                self._save_logs()

                return evaluation

        return {'error': 'Feedback ID not found'}

    @staticmethod
    def _calculate_accuracy(direction_match: bool, strength_ratio: float) -> float:
        """정확도 점수 계산"""
        if not direction_match:
            return 0.0

        # 강도가 정확할수록 높은 점수
        # 1.0 = 완벽한 예측
        # 2.0 = 예측의 2배 반응 (여전히 좋음)
        # 0.5 = 예측의 절반 반응 (덜 좋음)

        if strength_ratio <= 0.5:
            return 0.3
        elif strength_ratio <= 1.0:
            return 0.7 + (strength_ratio * 0.3)  # 0.7 ~ 1.0
        elif strength_ratio <= 1.5:
            return 0.95
        else:
            return 0.9

    @staticmethod
    def _get_weight_adjustment(direction_match: bool, strength_ratio: float) -> float:
        """
        가중치 조정값 반환

        방향 일치 + 강도 비슷하면 상향
        방향 불일치면 하향
        """
        if not direction_match:
            return -0.05  # 방향 틀리면 -5%

        if 0.8 <= strength_ratio <= 1.2:
            return +0.03  # 강도 비슷하면 +3%
        elif strength_ratio > 1.2:
            return +0.05  # 실제가 더 크면 +5%
        else:
            return -0.02  # 실제가 작으면 -2%

    def _save_logs(self):
        """피드백 로그 저장"""
        try:
            Path(self.log_path).parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, 'w', encoding='utf-8') as f:
                json.dump(
                    {'logs': self.logs, 'updated_at': datetime.now().isoformat()},
                    f,
                    ensure_ascii=False,
                    indent=2
                )
        except Exception as e:
            print(f"Error saving logs: {e}")

    def get_statistics(self) -> Dict:
        """통계 계산"""
        if not self.logs:
            return {'total_logs': 0}

        evaluated = [l for l in self.logs if l.get('evaluation')]

        if not evaluated:
            return {
                'total_logs': len(self.logs),
                'evaluated': 0,
                'pending': len(self.logs)
            }

        direction_matches = sum(1 for l in evaluated if l['evaluation'].get('direction_match'))
        avg_accuracy = sum(l['evaluation'].get('accuracy_score', 0) for l in evaluated) / len(evaluated)
        total_adjustment = sum(l['evaluation'].get('adjustment', 0) for l in evaluated)

        return {
            'total_logs': len(self.logs),
            'evaluated': len(evaluated),
            'pending': len(self.logs) - len(evaluated),
            'direction_accuracy': f"{direction_matches}/{len(evaluated)} ({int(direction_matches*100/len(evaluated))}%)",
            'average_accuracy_score': round(avg_accuracy, 3),
            'total_weight_adjustment': round(total_adjustment, 3)
        }


class WeightAdjuster:
    """온톨로지 가중치 조정"""

    def __init__(self, ontology_path: str = "data/ontology.json"):
        self.ontology_path = ontology_path
        self.ontology = None
        self._load_ontology()

    def _load_ontology(self):
        """온톨로지 로드"""
        try:
            with open(self.ontology_path, 'r', encoding='utf-8') as f:
                self.ontology = json.load(f)
        except Exception as e:
            print(f"Error loading ontology: {e}")

    def apply_adjustments(self, adjustments: Dict[str, float]):
        """
        가중치 조정 적용

        Args:
            adjustments: {edge_id: adjustment_value}
        """
        if not self.ontology:
            return False

        for edge in self.ontology.get('edges', []):
            edge_id = f"{edge['source']}_{edge['target']}"

            if edge_id in adjustments:
                original = edge['weight']
                adjustment = adjustments[edge_id]

                # 가중치는 0.0 ~ 1.0 범위 유지
                new_weight = max(0.0, min(1.0, original + adjustment))
                edge['weight'] = new_weight

                print(f"  {edge_id}: {original:.3f} → {new_weight:.3f} ({adjustment:+.3f})")

        # 저장
        try:
            with open(self.ontology_path, 'w', encoding='utf-8') as f:
                json.dump(self.ontology, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Error saving ontology: {e}")
            return False
