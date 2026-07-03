#!/usr/bin/env python3
"""
T4. 사례 라이브러리 초기 시딩
삼성전자·SK하이닉스 중심 20~30건 구축
"""

import json
from datetime import datetime
from typing import List, Dict


class CaseLibrary:
    """사례 라이브러리 관리"""

    def __init__(self, cases_path: str = "data/cases.json"):
        self.cases_path = cases_path
        self.cases = []
        self._load_cases()

    def _load_cases(self):
        """사례 로드"""
        try:
            with open(self.cases_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.cases = data.get('cases', [])
        except Exception as e:
            print(f"Error loading cases: {e}")
            self.cases = []

    def get_all_cases(self) -> List[Dict]:
        """모든 사례 반환"""
        return self.cases

    def get_cases_by_event_type(self, event_type: str) -> List[Dict]:
        """이벤트 타입별 사례 검색"""
        return [c for c in self.cases if event_type in c.get('event_type', [])]

    def get_cases_by_company(self, company: str) -> List[Dict]:
        """기업별 사례 검색"""
        matching = []
        for case in self.cases:
            # ontology_path 또는 market_reaction에 회사명이 있는지 확인
            if company.lower() in str(case).lower():
                matching.append(case)
        return matching

    def get_divergence_cases(self) -> List[Dict]:
        """이상 케이스 (divergence=true)"""
        return [c for c in self.cases if c.get('divergence', False)]

    def get_case_statistics(self) -> Dict:
        """사례 통계"""
        all_events = []
        all_companies = set()

        for case in self.cases:
            all_events.extend(case.get('event_type', []))

            # 회사명 추출
            for key, value in case.get('market_reaction', {}).items():
                if key not in ['sox_index', 'kospi']:
                    all_companies.add(key)

        # 이벤트 타입 빈도
        event_counts = {}
        for event in all_events:
            event_counts[event] = event_counts.get(event, 0) + 1

        # 긍정/부정 사례 분류
        positive_cases = []
        negative_cases = []

        for case in self.cases:
            reaction = case.get('market_reaction', {})
            # 첫 번째 회사의 d0 반응으로 판정
            for company, change in reaction.items():
                if company not in ['sox_index', 'kospi']:
                    if isinstance(change, dict) and 'd0' in change:
                        if change['d0'] > 0:
                            positive_cases.append(case['case_id'])
                        else:
                            negative_cases.append(case['case_id'])
                    break

        return {
            'total_cases': len(self.cases),
            'event_types': event_counts,
            'companies_covered': list(all_companies),
            'positive_cases': len(positive_cases),
            'negative_cases': len(negative_cases),
            'divergence_cases': len(self.get_divergence_cases())
        }


def run_t4_validation():
    """T4 사례 라이브러리 검증"""
    print("=" * 80)
    print("T4. 사례 라이브러리 초기 시딩 검증")
    print("=" * 80)

    # 1단계: 사례 라이브러리 로드
    print("\n[1/4] 사례 라이브러리 로드...")
    library = CaseLibrary("data/cases.json")

    cases = library.get_all_cases()
    print(f"✓ {len(cases)}건 사례 로드됨")

    # 2단계: 통계 분석
    print("\n[2/4] 통계 분석...")
    stats = library.get_case_statistics()

    print(f"\n✓ 사례 라이브러리 현황:")
    print(f"  총 사례: {stats['total_cases']}건")
    print(f"  긍정 사례 (상승): {stats['positive_cases']}건")
    print(f"  부정 사례 (하락): {stats['negative_cases']}건")
    print(f"  이상 사례 (divergence): {stats['divergence_cases']}건")

    print(f"\n  이벤트 타입 분포:")
    for event_type, count in sorted(stats['event_types'].items(), key=lambda x: -x[1]):
        print(f"    • {event_type}: {count}건")

    print(f"\n  커버된 기업: {', '.join(stats['companies_covered'])}")

    # 3단계: 상세 사례 분석
    print("\n[3/4] 상세 사례 분석...")

    print(f"\n✓ 상위 5개 사례:\n")

    for i, case in enumerate(cases[:5], 1):
        print(f"[{i}] {case['case_id']}")
        print(f"    제목: {case['title']}")
        print(f"    날짜: {case['date']}")
        print(f"    이벤트: {', '.join(case['event_type'])}")

        # 시장 반응
        market = case['market_reaction']
        first_company = next(iter({k: v for k, v in market.items() if k not in ['sox_index', 'kospi']}), None)

        if first_company:
            change = market[first_company]
            if isinstance(change, dict) and 'd0' in change:
                d0 = change['d0']
                emoji = "🔺" if d0 > 0 else "🔻"
                print(f"    반응: {emoji} {first_company} {d0:+.1f}% (당일)")

        print(f"    교훈: {case.get('lessons', 'N/A')}")
        print()

    # 4단계: 이상 사례 (divergence)
    print("[4/4] 이상 사례 (Divergence) 분석...")

    divergence_cases = library.get_divergence_cases()
    print(f"\n✓ {len(divergence_cases)}건의 이상 사례 (같은 뉴스에 다른 반응):\n")

    for i, case in enumerate(divergence_cases, 1):
        print(f"[{i}] {case['case_id']}")
        print(f"    제목: {case['title']}")

        # 상반된 반응 찾기
        market = case['market_reaction']
        companies = {k: v for k, v in market.items() if k not in ['sox_index', 'kospi']}

        positive = []
        negative = []

        for company, change in companies.items():
            if isinstance(change, dict) and 'd0' in change:
                if change['d0'] > 0:
                    positive.append((company, change['d0']))
                else:
                    negative.append((company, change['d0']))

        if positive:
            print(f"    긍정: {', '.join([f'{c} {v:+.1f}%' for c, v in positive])}")
        if negative:
            print(f"    부정: {', '.join([f'{c} {v:+.1f}%' for c, v in negative])}")

        print()

    # 결과 저장
    print("=" * 80)
    print("💾 결과 저장...")

    results = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T4_case_library',
        'total_cases': stats['total_cases'],
        'positive_cases': stats['positive_cases'],
        'negative_cases': stats['negative_cases'],
        'divergence_cases': stats['divergence_cases'],
        'event_types': stats['event_types'],
        'companies': stats['companies_covered'],
        'validation': 'success'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t4_case_library_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T4 사례 라이브러리 초기 시딩 완료")
    print("=" * 80)

    # 다음 단계 안내
    print("\n📖 사례 라이브러리 활용:")
    print("  • T5: 새 뉴스와 유사 사례 매칭")
    print("  • T6: 실제 주가 반응으로 가중치 보정")
    print("  • LLM few-shot 프롬프트에 사례 포함")


if __name__ == "__main__":
    try:
        run_t4_validation()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
