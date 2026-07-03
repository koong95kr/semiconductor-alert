# 반도체 관련주 선제 알림 시스템

미국 장 마감 후 ~ 아시아 개장 전의 시차를 활용하여 반도체 산업의 뉴스를 조기에 수집·분석·알림하는 시스템입니다.

## 🎯 목표

- **조기 정보 요약**: 뉴스를 사람보다 먼저 구조화해 제시
- **인과관계 시각화**: 온톨로지 기반 영향권 전파 계산
- **신뢰도 향상**: 다중 신호 교차검증으로 오탐 감소

## 📦 설치

### 요구사항
- Python 3.8+
- Anthropic API 키 (Claude 스코어링 활성화 시)

### 단계

```bash
# 1. 가상환경 생성
python -m venv venv
.\venv\Scripts\Activate  # Windows
source venv/bin/activate  # macOS/Linux

# 2. 의존성 설치
pip install -r requirements.txt

# 3. 환경변수 설정
cp .env.example .env
# .env 파일에서 ANTHROPIC_API_KEY 입력
```

## 🚀 사용법

### T1: 파이프라인 통합 (로컬 테스트)

**모의 데이터로 테스트:**
```bash
python test_pipeline.py
```

**실제 RSS 피드 수집 (Claude API 키 필요):**
```bash
python pipeline.py
```

**Claude API 호출 없이 실행:**
```bash
$env:SKIP_CLAUDE=1
python pipeline.py
```

## 📊 파이프라인 흐름

```
[RSS 수집] 
  ↓
[온톨로지 엔티티 매칭] (키워드 필터, 무비용)
  ↓
[LLM 스코어링] (Claude Haiku, 선택적)
  ↓
[영향권 전파 계산] (그래프 순회, 무비용)
  ↓
[알림 생성 및 저장]
```

## 📁 프로젝트 구조

```
semiconductor-alert/
├── data/
│   └── ontology.json          # 온톨로지 데이터 (노드, 엣지)
├── logs/                       # 실행 결과 저장
├── venv/                       # 가상환경
├── semiconductor_ontology.py   # 온톨로지 모듈
├── semiconductor_news_alert.py # 뉴스 수집 및 분석
├── pipeline.py                 # T1 파이프라인 (실제 RSS)
├── test_pipeline.py            # T1 로컬 테스트 (모의 데이터)
├── requirements.txt            # 의존성
├── .env.example                # 환경변수 템플릿
└── README.md                   # 이 파일
```

## 🔧 주요 모듈

### SemiconductorOntology
- `detect_entities()`: 텍스트에서 온톨로지 엔티티 감지
- `propagate_impact()`: 소스 노드에서 출발한 영향권 전파 계산
- `get_impact_paths()`: 영향 경로 추적

### NewsAlert
- `fetch_rss_feeds()`: RSS 피드 수집
- `filter_by_ontology()`: 온톨로지 기반 필터링
- `score_with_claude()`: Claude API로 뉴스 점수화
- `generate_alert()`: 알림 메시지 생성

## 📝 온톨로지 구조

### 노드 타입
- **hyperscaler**: Meta, Nvidia, Amazon, Google, Microsoft
- **memory**: Micron, SK Hynix, Samsung Electronics
- **foundry**: TSMC, Intel
- **fabless**: AMD, Qualcomm, Broadcom
- **equipment**: ASML, Lam Research, Applied Materials
- **neocloudcompute**: CoreWeave, Crusoe Energy
- **concept**: 공급과잉, 수요급증, AI CapEx, 클라우드사업진출
- **market_index**: Philadelphia Semiconductor Index

### 관계 유형
- `demand_driver_of`: 수요 증가
- `supplies_from`: 공급 관계
- `competes_with`: 경쟁 관계
- `threatens_demand`: 수요 위협
- `negative_pressure_on`: 부정적 영향
- `positive_pressure_on`: 긍정적 영향
- `may_trigger`: 유발 가능성

## 🔄 개발 로드맵

**Phase 1 (현재)**: MVP — 알림이 실제로 온다
- ✅ T1: 파이프라인 통합
- ⏳ T2: 로컬 실검증 (실제 RSS)
- ⏳ T3: 시장지표 모듈 (yfinance)

**Phase 2**: 정확도 — 알림을 믿을 수 있다
- T4: 사례 라이브러리 초기 시딩
- T5: 유사도 매칭
- T6: 피드백 루프
- T7: 인물 키워드 확장

**Phase 3**: 운영 — 매일 쓰게 된다
- T8: 알림 채널 연동 (Slack/카톡)
- T9: 스케줄러 자동화
- T10: 중복기사 클러스터링

**Phase 4**: 확장 — 필요해지면
- T11: 온톨로지 신규제안 파이프라인
- T12: Threads API 등 소셜 수집
- T13: 이벤트 캘린더 연동
- T14: 그래프DB/회귀모델 고도화

## ⚠️ 주의사항

### RSS 피드 제한
- Bloomberg/Reuters 원문 크롤링은 robots.txt 위반으로 미지원
- X/트위터는 무료 API 폐지로 미지원 (유료 API 필요)
- 공식 RSS + 공식 API만 사용

### 비용 최적화
- 파이썬 필터로 LLM 호출 최소화
- 제목+요약만 입력 (본문 제외)
- 배치 처리로 API 호출 횟수 축소

### 법률 고려사항
- 개인 테스트: 낮은 리스크
- 서비스화: 저작권, 유사투자자문업, 개인정보보호법 사전 검토 필수

## 📊 출력 예시

```
================================================================================
🔔 알림
================================================================================

🔻 [90%] Meta to Enter Cloud Computing Business...
   기업: Meta, 공급과잉
   요약: 메타 클라우드 진출, 공급 우려
   출처: Bloomberg | https://...

   ├─ Meta 영향권:
   │  └─ 클라우드사업진출: 90%
   │  └─ CoreWeave: 81%
   │  └─ 공급과잉: 76%
```

## 📧 문의

개인 학습/테스트 목적의 프로젝트입니다. 서비스화 시 법률 자문을 받으세요.
