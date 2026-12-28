# dBM_Link

生体情報リンク＋バイタル連動の機序一式です。スマートフォンのヘルスストアを土台とし、ウェアラブルデバイス（Garmin を想定、他デバイスへの改変適用方法も同梱）を補完として、単一の変数ストアへ集約し、疲労バンドの導出と状態報告、疲労に応じた応答調整（hospitality）までを運用します。

This folder contains the dBM_Link mechanism as a whole: a smartphone health store as the base source, supplemented by a wearable device (Garmin assumed, with adaptation notes for other devices included), aggregated into a single variable store, with fatigue-band derivation, state reports, and fatigue-aware response adjustment (hospitality).

## 読み方 / How to read this folder

- 導入する場合は、まず `INSTALL_PROMPT.md` をお読みください。Garmin 以外のデバイスを使う場合は、併せて `AGENT_GUIDE.md` と `ADAPTATION.md` をお読みください。
- 機序の定義は `dbm_link.json`、そのスキーマは `schemas/`、設定例は `config.example.json`、導入手順の詳細は `install.md`、検証は `verify/` にあります。

- To install, read `INSTALL_PROMPT.md` first. If the supplementary device is not a Garmin, also read `AGENT_GUIDE.md` and `ADAPTATION.md`.
- The mechanism is defined in `dbm_link.json`, with schemas in `schemas/`, an example configuration in `config.example.json`, detailed installation notes in `install.md`, and verification in `verify/`.

## 任意機能：アクティビティ・パフォーマンス分析 / Optional capability: activity performance analysis

v1.1.0 で、任意機能としてアクティビティ・パフォーマンス分析を追加しました。データ源からアクティビティデータ（個別アクティビティの記録、または日次集計の活動量指標）を取得できる環境でのみ有効になり、取得できない環境では無効のまま、他の機能に影響しません。分析内容は、当日の活動時間の内訳（活動／高活動／座位）、直近7日の強度分数（中強度・高強度とその合計）と週間目標に対する進捗、歩数・距離・活動カロリーの7日推移、フロア数、セッション単位のデータがある場合の直近セッションの要約（ペース・心拍ゾーン等）です。結果は変数ストアの `activity` ブロックへ統合され、状態報告へ任意で含めることができます。疲労バンドの判定には介入しません。定義の正本は `dbm_link.json` の `activity_analysis` 節です。

Version 1.1.0 adds activity performance analysis as an optional capability. It is enabled only where activity data (per-activity session records, or daily activity aggregates) can be obtained from a data source; where it cannot, the capability stays disabled and does not affect any other part of the mechanism. The analysis covers the current day's activity time breakdown (active / highly active / sedentary), intensity minutes over the last 7 days (moderate and vigorous, and their total) against a weekly goal, the 7-day trend of steps, distance and active energy, floors climbed, and — when session records are available — a summary of the most recent session (pace, heart-rate zones, and so on). Results are merged into the `activity` block of the variable store and may be included in state reports. The analysis never enters the fatigue-band derivation. The authoritative definition is the `activity_analysis` section of `dbm_link.json`.

## 方針 / Policy

本フォルダの文書は、エージェントが一意に解釈できるようにする目的のため、敢えて、実際にAIが解釈できたものをそのまま出力・公開しています。人間にとっての読みやすさよりも、エージェントにとっての解釈の一意性を優先した構成です。

The documents in this folder are, for the purpose of enabling an agent to interpret them uniquely and unambiguously, deliberately published in the very form that an AI has actually been able to interpret. Their structure gives priority to uniqueness of interpretation by agents over readability for human readers.

本フォルダの文書の解釈および出力を行ったAIは、実験モデル **Muse Wonder** です。

The AI that interpreted and produced the documents in this folder is the experimental model **Muse Wonder**.

## 著作権 / Copyright

本フォルダに含まれる著作物の著作権は、作者（森 / orzted）に帰属します。

The copyright in the works contained in this folder belongs to the author (Mori / orzted).
