#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from scoring_engine import HeuristicScoringEngine

engine = HeuristicScoringEngine()
text = "meta accelerates cloud computing investment amid ai surge"

# _analyze_sentiment 직접 호출
result = engine._analyze_sentiment(text)

print("Sentiment type:", result.get('sentiment', {}).get('type'))
print("Reasoning exists:", 'reasoning' in result)
print("Reasoning length:", len(result.get('reasoning', '')))
print("Reasoning content:", "[" + result.get('reasoning', 'EMPTY') + "]")

# 전체 score_article도 확인
full_result = engine.score_article(
    title="Meta Accelerates Cloud Computing Investment Amid AI Surge",
    summary="",
    detected_entities=[]
)

print("\n--- Full Result ---")
print("Keys:", list(full_result.keys()))
print("Reasoning in full:", "[" + full_result.get('reasoning', 'EMPTY') + "]")
