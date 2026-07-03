"""
유사도 매칭 엔진 (2단계 하이브리드)
1차: 온톨로지 경로 구조 매칭 (무료)
2차: 임베딩 의미 매칭 (무료 로컬 모델)
"""

import json
from typing import List, Dict, Tuple
from pathlib import Path


class SimilarityMatcher:
    """2단계 하이브리드 유사도 매칭"""

    def __init__(self, cases_path: str = "data/cases.json"):
        self.cases_path = cases_path
        self.cases = []
        self.embeddings_cache = {}
        self._load_cases()

        # Embedding 모델 로드 (처음에만)
        self.embedding_model = None
        try:
            from sentence_transformers import SentenceTransformer
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            print(f"Warning: Embedding model not available: {e}")

    def _load_cases(self):
        """사례 로드"""
        try:
            with open(self.cases_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.cases = data.get('cases', [])
        except Exception as e:
            print(f"Error loading cases: {e}")

    def _compute_path_similarity(self, new_path: List[str], case_path: List[str]) -> float:
        """
        온톨로지 경로 기반 유사도 (1차)
        두 경로의 겹치는 노드 비율
        """
        if not new_path or not case_path:
            return 0.0

        new_set = set(new_path)
        case_set = set(case_path)

        # Jaccard 유사도
        intersection = len(new_set & case_set)
        union = len(new_set | case_set)

        if union == 0:
            return 0.0

        return intersection / union

    def _compute_semantic_similarity(self, new_text: str, case_title: str) -> float:
        """
        임베딩 기반 의미 유사도 (2차)
        코사인 유사도
        """
        if not self.embedding_model:
            return 0.0

        try:
            # 캐시 확인
            cache_key = f"emb_{hash(case_title) % 1000000}"

            if cache_key not in self.embeddings_cache:
                case_embedding = self.embedding_model.encode(case_title, convert_to_tensor=False)
                self.embeddings_cache[cache_key] = case_embedding
            else:
                case_embedding = self.embeddings_cache[cache_key]

            new_embedding = self.embedding_model.encode(new_text, convert_to_tensor=False)

            # 코사인 유사도
            from sklearn.metrics.pairwise import cosine_similarity
            similarity = cosine_similarity([new_embedding], [case_embedding])[0][0]

            return float(similarity)
        except Exception as e:
            print(f"Semantic similarity error: {e}")
            return 0.0

    def find_similar_cases(
        self,
        new_news: Dict,
        top_k: int = 3,
        structure_weight: float = 0.4,
        semantic_weight: float = 0.6
    ) -> List[Dict]:
        """
        유사 사례 찾기 (2단계 하이브리드)

        Args:
            new_news: 새 뉴스 {"title": "...", "summary": "...", "detected_entities": [...]}
            top_k: 반환할 상위 사례 수
            structure_weight: 구조 매칭 가중치
            semantic_weight: 의미 매칭 가중치

        Returns:
            유사도와 함께 정렬된 사례 리스트
        """
        if not self.cases:
            return []

        # 새 뉴스의 온톨로지 경로 추출
        new_path = new_news.get('detected_entities', [])
        new_text = f"{new_news.get('title', '')} {new_news.get('summary', '')}"

        # 모든 사례에 대해 유사도 계산
        scores = []

        for case in self.cases:
            case_id = case.get('case_id', '')
            case_path = case.get('ontology_path', [])
            case_title = case.get('title', '')

            # 1차: 구조 매칭
            structure_sim = self._compute_path_similarity(new_path, case_path)

            # 2차: 의미 매칭
            semantic_sim = self._compute_semantic_similarity(new_text, case_title)

            # 가중 결합
            combined_score = (
                structure_weight * structure_sim +
                semantic_weight * semantic_sim
            )

            scores.append({
                'case_id': case_id,
                'case': case,
                'structure_similarity': round(structure_sim, 3),
                'semantic_similarity': round(semantic_sim, 3),
                'combined_score': round(combined_score, 3)
            })

        # 상위 K개 반환
        scores.sort(key=lambda x: x['combined_score'], reverse=True)
        return scores[:top_k]

    def generate_similarity_report(self, new_news: Dict, similar_cases: List[Dict]) -> str:
        """유사도 리포트 생성"""
        report = []
        report.append("=" * 80)
        report.append("📚 유사 사례 분석")
        report.append("=" * 80)

        report.append(f"\n새 뉴스: {new_news.get('title', 'N/A')[:70]}")
        report.append(f"감지된 엔티티: {', '.join(new_news.get('detected_entities', []))}")

        if not similar_cases:
            report.append("\n유사 사례 없음")
            return "\n".join(report)

        report.append(f"\n유사 사례: {len(similar_cases)}건\n")

        for i, match in enumerate(similar_cases, 1):
            case = match['case']
            report.append(f"[{i}] {case.get('case_id', 'N/A')} (종합: {match['combined_score']:.1%})")
            report.append(f"    제목: {case.get('title', 'N/A')[:60]}")
            report.append(f"    구조 유사도: {match['structure_similarity']:.1%}")
            report.append(f"    의미 유사도: {match['semantic_similarity']:.1%}")

            # 시장 반응
            market = case.get('market_reaction', {})
            first_company = next(
                iter({k: v for k, v in market.items() if k not in ['sox_index', 'kospi']}),
                None
            )
            if first_company:
                change = market[first_company]
                if isinstance(change, dict) and 'd0' in change:
                    emoji = "🔺" if change['d0'] > 0 else "🔻"
                    report.append(f"    시장반응: {emoji} {first_company} {change['d0']:+.1f}% (당일)")

            report.append(f"    교훈: {case.get('lessons', 'N/A')[:60]}")
            report.append("")

        report.append("=" * 80)
        return "\n".join(report)
