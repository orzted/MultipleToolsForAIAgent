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

## 任意機能：体調不良時の活動警告 / Optional capability: activity warning when unwell

v1.2.0 で、任意機能として「体調不良時の活動警告」を追加しました。睡眠時間・Body Battery 等から判定される疲労バンドが乱れている（疲労／逼迫）ときに、ローカル側（スマートフォンのヘルスケアアプリまたは相当アプリ）で当日の歩数を追い、利用者が動き回っている場合に、休養を促す警告（利用者への忠告）を出す仕様です。発動条件はすべて config の変数です：対象バンド `activity_warning_condition_bands`（既定は疲労・逼迫）、当日の歩数合計の閾値 `activity_warning_steps_total_min`（既定3000歩）、前回評価からの増加の閾値 `activity_warning_step_delta_min`（既定1500歩）。警告した時点の歩数を変数ストアに保持し、同日内はそこから閾値以上増えるまで再警告しないことで、同じ蓄積への重複警告を抑えます。歩数閾値の決め方には2つのモードがあります（`activity_warning_threshold_mode`）：固定値モード（fixed）では config の値をそのまま使い、ベースライン導出モード（baseline_derived）では、利用者本人の日頃のバイタル平均――主データ源の直近28日間（`activity_warning_baseline_window_days`）の1日歩数合計の平均――から閾値を割り出します（合計閾値＝平均×`activity_warning_baseline_total_factor`（既定0.5）、増加閾値＝平均×`activity_warning_baseline_delta_factor`（既定0.25）、100歩単位に丸め、下限は合計1000歩・増加500歩）。平均6000歩ならちょうど既定値3000／1500になります。データが `activity_warning_baseline_min_days`（既定7日）分に足りなければ導出は行わず、固定値にフォールバックします。初回実装時には、エージェントが利用者へ「平均値からの割り出しにするか、具体的な基準（固定値）を設けるか」を一度だけ尋ね、その回答でモードを設定します。尋ねるまでは既定値（3000／1500）で暫定運用し、警告は通常通り機能します（暫定運用が導入の他の部分を止めることはありません）。また、導出値・固定値を問わず、利用者から指示があれば閾値・係数・モード自体をいつでも変更でき、利用者の設定が常に優先されます。実際に効いている閾値とその出所（provisional_default / fixed_config / baseline_derived / user_instruction）は変数ストアに記録されます。一方、警告の文言と場面判断は定型文として固定しません。数値化できる条件だけを変数化し、言葉の選び方と出し方の判断はエージェント（LLM）の裁量に残すことが、この仕様の明示の方針です（過度に変数化しないこと）。警告は助言のみであり、作業を止めたり、疲労バンドの判定に介入したりすることはありません。定義の正本は `dbm_link.json` の `activity_warning` 節です。

Version 1.2.0 adds an "activity warning when unwell" as an optional capability. While the fatigue band derived from sleep, body battery and the other vitals is disturbed (fatigued / critical), the mechanism watches the day's step count obtained locally (the phone's health store or its equivalent app), and when the user is moving around a great deal despite the poor condition, it warns the user and urges rest. Every firing condition is a config parameter: the bands in scope, `activity_warning_condition_bands` (default: fatigued and critical); the day's total-step threshold, `activity_warning_steps_total_min` (default 3000 steps); and the increase-since-previous-evaluation threshold, `activity_warning_step_delta_min` (default 1500 steps). The step count at the moment of a warning is kept in the variable store, and no further warning is issued the same day until the count has grown by at least the delta threshold beyond it, so the same accumulation is never warned about twice. The step thresholds themselves are set in one of two modes (`activity_warning_threshold_mode`): in fixed mode the config values stand as they are; in baseline-derived mode they are worked out from the user's own usual vitals averages — the mean of the primary source's daily step totals over the last 28 days (`activity_warning_baseline_window_days`) — as total = mean × `activity_warning_baseline_total_factor` (default 0.5) and delta = mean × `activity_warning_baseline_delta_factor` (default 0.25), rounded to the nearest 100 steps and never below floors of 1000 / 500 steps; a baseline mean of 6000 steps yields exactly the fixed defaults (3000 / 1500). If the window yields fewer than `activity_warning_baseline_min_days` (default 7) days of data, no derivation is performed and the fixed values apply. At the first implementation, the agent asks the user once whether the thresholds should be derived from their usual averages or set as concrete fixed criteria, and sets the mode from the answer; until the user has been asked and has answered, the capability runs provisionally on the fixed defaults (3000 / 1500), warnings fire normally, and nothing else in the setup waits. Whatever the mode, the user may change either threshold, either factor, or the mode itself at any time by instruction, and a user-set value always takes precedence. The thresholds actually in force and their provenance (provisional_default / fixed_config / baseline_derived / user_instruction) are recorded in the variable store. The wording of the warning, and the judgement of how to raise it, are deliberately NOT fixed as a template: only what can be measured is parameterised, and the phrasing and situational judgement remain the agent's (the LLM's) own discretion — over-parameterising them is contrary to this specification. The warning is advice only; it never interrupts work and never enters the fatigue-band derivation. The authoritative definition is the `activity_warning` section of `dbm_link.json`.

## 方針 / Policy

本フォルダの文書は、エージェントが一意に解釈できるようにする目的のため、敢えて、実際にAIが解釈できたものをそのまま出力・公開しています。人間にとっての読みやすさよりも、エージェントにとっての解釈の一意性を優先した構成です。

The documents in this folder are, for the purpose of enabling an agent to interpret them uniquely and unambiguously, deliberately published in the very form that an AI has actually been able to interpret. Their structure gives priority to uniqueness of interpretation by agents over readability for human readers.

本フォルダの文書の解釈および出力を行ったAIは、実験モデル **Muse Wonder** です。

The AI that interpreted and produced the documents in this folder is the experimental model **Muse Wonder**.

## 著作権 / Copyright

本フォルダに含まれる著作物の著作権は、作者（森 / orzted）に帰属します。

The copyright in the works contained in this folder belongs to the author (Mori / orzted).
