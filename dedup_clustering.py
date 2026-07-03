"""
T10. 중복기사 클러스터링
유사 뉴스 감지 및 중복 제거
"""

import numpy as np
from typing import List, Dict, Tuple, Set


class DuplicateDetector:
    """중복 기사 감지 및 클러스터링"""

    def __init__(self, threshold: float = 0.5):
        """
        초기화

        Args:
            threshold: 유사도 임계값 (0-1)
        """
        self.threshold = threshold
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been'
        }

    def embed_texts(self, texts: List[str]) -> List[Set[str]]:
        """텍스트를 단어 집합으로 변환"""
        word_sets = []
        for text in texts:
            words = set(
                word.lower() for word in text.split()
                if word.lower() not in self.stop_words and len(word) > 2
            )
            word_sets.append(words)
        return word_sets

    def compute_similarity(self, set1: Set[str], set2: Set[str]) -> float:
        """Jaccard 유사도 계산"""
        if not set1 or not set2:
            return 0.0
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        return intersection / union if union > 0 else 0.0

    def find_similar_pairs(self, news_items: List[Dict]) -> List[Tuple]:
        """
        유사한 뉴스 쌍 찾기

        Returns:
            [(idx1, idx2, similarity), ...]
        """
        if len(news_items) < 2:
            return []

        titles = [item.get('title', '') for item in news_items]
        embeddings = self.embed_texts(titles)

        similar_pairs = []

        for i in range(len(news_items)):
            for j in range(i + 1, len(news_items)):
                similarity = self.compute_similarity(embeddings[i], embeddings[j])
                if similarity >= self.threshold:
                    similar_pairs.append((i, j, similarity))

        return similar_pairs

    def cluster_news(self, news_items: List[Dict], eps: float = 0.35) -> Dict:
        """
        단순 유사도 기반 뉴스 클러스터링

        Args:
            news_items: 뉴스 리스트
            eps: 유사도 임계값

        Returns:
            {cluster_id: [뉴스들], ...}
        """
        if len(news_items) < 2:
            return {0: [(0, item) for item in news_items]}

        # 간단한 그리디 클러스터링
        titles = [item.get('title', '') for item in news_items]
        embeddings = self.embed_texts(titles)

        assigned = [False] * len(news_items)
        clusters = {}
        cluster_id = 0

        for i in range(len(news_items)):
            if assigned[i]:
                continue

            cluster = [(i, news_items[i])]
            assigned[i] = True

            for j in range(i + 1, len(news_items)):
                if not assigned[j]:
                    similarity = self.compute_similarity(embeddings[i], embeddings[j])
                    if similarity >= (1 - eps):
                        cluster.append((j, news_items[j]))
                        assigned[j] = True

            clusters[cluster_id] = cluster
            cluster_id += 1

        return clusters

    def select_best_from_cluster(self, cluster: List[Tuple],
                                 score_key: str = 'impact_strength') -> Dict:
        """
        클러스터에서 최고 신뢰도 기사 선택

        Args:
            cluster: [(idx, news_item), ...] 튜플 리스트
            score_key: 점수 키

        Returns:
            가장 좋은 기사 (score 포함)
        """
        if not cluster:
            return None

        best = max(cluster, key=lambda x: x[1].get(score_key, 0))
        idx, news = best

        result = dict(news)
        result['cluster_size'] = len(cluster)
        result['representative'] = True

        return result

    def deduplicate_news(self, news_items: List[Dict]) -> Tuple[List[Dict], Dict]:
        """
        뉴스 중복 제거

        Returns:
            (최종 뉴스 리스트, 통계)
        """
        if len(news_items) < 2:
            return news_items, {'deduped': 1, 'clusters': 1, 'removed': 0, 'dedup_rate': 0}

        # 클러스터링
        clusters = self.cluster_news(news_items)

        # 각 클러스터에서 최고 점수 기사 선택
        deduped = []
        for cluster_id, cluster_items in clusters.items():
            best = self.select_best_from_cluster(cluster_items)
            if best:
                deduped.append(best)

        # 통계
        stats = {
            'total_input': len(news_items),
            'clusters': len(clusters),
            'deduped': len(deduped),
            'removed': len(news_items) - len(deduped),
            'dedup_rate': (len(news_items) - len(deduped)) / len(news_items) if news_items else 0
        }

        return deduped, stats

    def _compute_distance_matrix(self, embeddings: List[Set[str]]) -> np.ndarray:
        """거리 행렬 계산"""
        n = len(embeddings)
        distances = np.zeros((n, n))

        for i in range(n):
            for j in range(n):
                distances[i][j] = 1 - self.compute_similarity(embeddings[i], embeddings[j])

        return distances

    def generate_report(self, news_items: List[Dict]) -> str:
        """중복 감지 리포트 생성"""
        if len(news_items) < 2:
            return "기사가 2개 미만이므로 중복 검사 불필요\n"

        similar_pairs = self.find_similar_pairs(news_items)
        clusters = self.cluster_news(news_items)

        report = []
        report.append(f"총 기사 수: {len(news_items)}")
        report.append(f"유사한 쌍: {len(similar_pairs)}개")
        report.append(f"클러스터: {len(clusters)}개")
        report.append("")

        if similar_pairs:
            report.append("발견된 중복 (유사도 > 0.60):")
            for i, j, sim in sorted(similar_pairs, key=lambda x: x[2], reverse=True)[:5]:
                report.append(f"  [{sim:.1%}] '{news_items[i].get('title', '')[:40]}' ↔ '{news_items[j].get('title', '')[:40]}'")

        report.append("")
        report.append("클러스터 분석:")
        for cluster_id, items in sorted(clusters.items(), key=lambda x: len(x[1]), reverse=True):
            if len(items) > 1:
                report.append(f"  클러스터 {cluster_id}: {len(items)}개 기사")
                for idx, news in items[:2]:
                    report.append(f"    - {news.get('title', '')[:50]}")

        return "\n".join(report)
