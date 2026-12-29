# 挙動確認結果（verify/RESULTS.md）

検証ハーネス `verify/verify.py`（Python 標準ライブラリのみ。jsonschema が
利用可能な環境では JSON Schema 検証に併用する）による確認結果。
バンド導出の閾値はすべて `dbm_link.json` から実行時に読み込んでおり、
ハーネス側には固定値を持たない。

v1.1.0 では、任意機能「アクティビティ・パフォーマンス分析」
（`activity_analysis` 節）の整合確認が加わり、検証項目は全30件となった。
その後、アクティビティのデータ源優先順位（3段）と主データ源の
プラットフォーム相当（iOS / Android）の宣言確認が加わり、全33件となった。

v1.2.0 では、任意機能「体調不良時の活動警告」（`activity_warning` 節）の
整合確認が加わり、検証項目は全54件となった。追加された確認は、節の存在と
任意機能としての宣言、発動条件（対象バンド・歩数合計閾値・増加閾値）が
すべて config パラメータであり既定値が仕様通りであること、警告文言が
定型文として固定されていないことの宣言、重複抑制の状態が変数ストアに
定義され初期状態が null であること、そして発動規則そのものの挙動
（バンドの門、合計／増加の閾値、重複抑制と再発動）である。閾値は
ハーネス側に固定値を持たず、定義 JSON と config から実行時に読み込む。

v1.2.0 の未公開改訂として、活動警告の閾値ポリシー
（`activity_warning.threshold_policy`）の整合確認が加わり、検証項目は
全78件となった。追加された確認は、閾値モード（fixed /
baseline_derived）とベースライン導出の入力パラメータ（窓28日・
最少7日・係数0.5／0.25）がすべて config パラメータであること、導出が
日次歩数の平均を消費し下限（1000／500）を持つこと、データ不足時は
固定値へフォールバックすること、利用者指示による上書きが常に優先
されること、初回実装時のヒアリング手順と回答までの暫定運用
（既定値3000／1500）が宣言されていること、実効閾値とその出所
（provisional_default / fixed_config / baseline_derived /
user_instruction）が変数ストアに定義され初期状態が null であること、
そして閾値解決そのものの挙動（平均6000→3000／1500、平均8000→
4000／2000、低平均では下限の適用、データ不足と fixed モードでは
固定値、利用者指示が導出に優先）である。

v1.2.1 では、活動警告に第2のトリガー（深夜まで起きている場合）を
追加し、発動条件を OR 構造に拡張した整合確認が加わり、検証項目は
全94件となった。追加された確認は、トリガーが帯域条件のもとで
moving / late_night の2分岐の OR（branch_match = any）として宣言
されていること、深夜の時刻 `activity_warning_late_night_hour`
（既定23）が config パラメータであり、利用者の現在地のローカル
時刻（基準時）で判定する旨が明記されていること、発動した分岐と
発動時刻（last_warned_branch / last_warned_at）が変数ストアに
定義され初期状態が null であり writer が記録すること、そして
深夜トリガーの発動規則そのものの挙動（23時以降で起きていれば
歩数が少なくても発動する、22時では発動しない、起きていなければ
発動しない、帯域外では発動しない、日付を跨いだ深夜も同じ夜として
発動する、同じ夜には再警告しない、歩数側の重複抑制が効いていても
深夜側で発動する）である。

## 実行1：パッケージ原位置での検証

`python3 verify/verify.py` → **94 checks, 94 passed, 0 failed**

- config.example.json parses — PASS
- dbm_link.json vs schemas/dbm_link.schema.json (jsonschema) — PASS
- fresh store schema id — PASS
- fresh store vs schemas/dbm_link-vars.schema.json (jsonschema) — PASS
- band: resting HR 71, sleep 10.77h, BB 85, stress 19 -> fatigued — PASS
- band: BB 6 alone -> critical — PASS
- band: resting HR 75 alone -> critical — PASS
- band: sleep 4.5h alone -> critical — PASS
- band: sleep 8h, resting HR 65, deep ratio 0.15, BB 80, stress 20 -> good — PASS
- band: sleep 7.5h, resting HR 68, BB 40, stress 30 -> normal — PASS
- band: BB 85 alone (all else null) -> normal — PASS
- band: stress 80 alone -> critical — PASS
- merge: supplementary fields written — PASS
- merge: updated_at set on write — PASS
- merge: partial primary update preserves supplementary fields — PASS
- merge: untouched fields preserved (token block still null) — PASS
- merge: band recomputed after merge (resting HR 71 -> fatigued) — PASS
- merged store vs schemas/dbm_link-vars.schema.json (jsonschema) — PASS
- missing store recreated from fixed schema — PASS
- unreadable store recreated from fixed schema — PASS
- activity_analysis section present — PASS
- activity_analysis is an optional capability — PASS
- activity_analysis declares non-interference with fatigue_bands — PASS
- activity_analysis weekly goal is a config parameter — PASS
- activity_analysis source_priority has three ordered tiers — PASS
- activity_analysis fallback is tier-by-tier and keeps the source — PASS
- primary source declares platform equivalents (iOS / Android) — PASS
- variable_store.fields defines the activity block — PASS
- fresh store activity block starts null — PASS
- no fatigue-band criterion reads an activity field — PASS
- merge: activity fields written — PASS
- merge: activity update preserves vitals and leaves the band unchanged — PASS
- store with activity block vs schemas/dbm_link-vars.schema.json (jsonschema) — PASS
- activity_warning section present — PASS
- activity_warning is an optional capability — PASS
- activity_warning condition_bands default to fatigued and critical — PASS
- activity_warning condition_bands is a config parameter — PASS
- activity_warning steps_total_min is a config parameter (default 3000) — PASS
- activity_warning step_delta_min is a config parameter (default 1500) — PASS
- activity_warning wording is deliberately not a fixed template — PASS
- activity_warning declares non-interference with fatigue_bands — PASS
- variable_store.fields defines the activity_warning dedup state — PASS
- fresh store activity_warning state starts null — PASS
- activity_warning has a store writer for its dedup state — PASS
- warn: fatigued, total 3500 >= 3000 -> fires — PASS
- warn: fatigued, total 2000, delta 1600 >= 1500 -> fires — PASS
- warn: fatigued, total 2000, delta 500 -> silent — PASS
- warn: normal band, total 9000 -> silent — PASS
- warn: good band, total 9000 -> silent — PASS
- warn: critical, total 3200 but only +200 since last warning -> suppressed — PASS
- warn: fatigued, total 5000, +2000 since last warning -> fires again — PASS
- warn: fatigued, total 4600, delta 1600 and +1600 since last warning -> fires — PASS
- merge: activity_warning dedup state written, band unchanged — PASS
- store with activity_warning state vs schemas/dbm_link-vars.schema.json (jsonschema) — PASS
- activity_warning trigger is an OR of moving / late_night branches — PASS
- activity_warning late_night_hour is a config parameter (default 23) — PASS
- activity_warning late_night is judged by the local time at the user's location — PASS
- variable_store.fields defines the activity_warning branch state — PASS
- fresh store activity_warning branch state starts null — PASS
- activity_warning writer records the branch and the time — PASS
- late: fatigued, few steps, 23:00 local and awake -> fires — PASS
- late: fatigued, few steps, 22:00 local and awake -> silent — PASS
- late: fatigued, few steps, 23:00 local but not awake -> silent — PASS
- late: normal band, 23:00 local and awake -> silent — PASS
- late: critical, 01:00 local (same night) and awake -> fires — PASS
- late: fatigued, 23:00, already warned this night -> suppressed — PASS
- late: fatigued, 23:00, warned on a previous night -> fires — PASS
- late: fatigued, step warning suppressed but late night -> fires — PASS
- merge: activity_warning branch state written, band unchanged — PASS
- store with activity_warning branch state vs schemas/dbm_link-vars.schema.json (jsonschema) — PASS
- activity_warning threshold_policy present — PASS
- activity_warning threshold mode is a config parameter (default fixed) — PASS
- activity_warning baseline window_days is a config parameter (default 28) — PASS
- activity_warning baseline min_days is a config parameter (default 7) — PASS
- activity_warning baseline total_factor is a config parameter (default 0.5) — PASS
- activity_warning baseline delta_factor is a config parameter (default 0.25) — PASS
- activity_warning baseline derivation consumes the mean of daily steps — PASS
- activity_warning baseline derivation has floors (1000 / 500) — PASS
- activity_warning baseline falls back to fixed values on insufficient data — PASS
- activity_warning user override takes precedence at any time — PASS
- activity_warning first-run consultation asks the user once — PASS
- activity_warning provisional operation uses the fixed defaults until consulted — PASS
- activity_warning provenance names the four threshold sources — PASS
- variable_store.fields defines the effective thresholds and their source — PASS
- fresh store activity_warning thresholds start null — PASS
- activity_warning has a store writer for its threshold state — PASS
- thresholds: baseline mean 6000 -> derived 3000 / 1500 — PASS
- thresholds: baseline mean 8000 -> derived 4000 / 2000 — PASS
- thresholds: baseline mean 1200 -> floors 1000 / 500 — PASS
- thresholds: baseline with too few days -> fixed values — PASS
- thresholds: fixed mode ignores the baseline — PASS
- thresholds: user instruction overrides the derivation — PASS
- merge: activity_warning effective thresholds written, band unchanged — PASS
- store with activity_warning thresholds vs schemas/dbm_link-vars.schema.json (jsonschema) — PASS

## 実行2：新規デプロイの模擬

パッケージ一式を一時ディレクトリへコピーし、展開先コピーの
`verify/verify.py` を展開先の `dbm_link.json` に対して実行した。

→ **94 checks, 94 passed, 0 failed（RESULT: ALL CHECKS PASSED）**

## 結論

定義 JSON のスキーマ適合、変数ストアの統合規律（部分更新での他フィールド
保持、欠落・破損時の固定スキーマ再作成）、疲労バンド導出の全ケースに加え、
v1.1.0 の任意機能（アクティビティ・パフォーマンス分析）について、定義節の
存在と任意機能としての宣言、週間強度目標の設定パラメータ化、変数ストアの
`activity` ブロックの初期状態（全 null）と統合時の保持、そしてアクティビティ
値が疲労バンド導出に介入しないことが、原位置と新規展開先の双方で仕様通りに
動作することを確認した。併せて、アクティビティのデータ源優先順位が3段の
順序付きで定義され、段ごとのフォールバックが出所を保持すること、主データ源に
プラットフォーム相当（iOS = Apple Health / Android = Health Connect）が
宣言されていることも確認した。

さらに v1.2.0 の任意機能（体調不良時の活動警告）について、発動条件の
全パラメータ化（対象バンド既定＝疲労・逼迫、歩数合計閾値既定3000、
増加閾値既定1500）と config 側の値の一致、警告文言を定型文として
固定しない旨の宣言、重複抑制の状態（警告済み歩数・日付）の変数ストア
定義と初期 null、発動規則の挙動（バンド外では歩数が多くても発動しない、
合計または増加のいずれかで発動する、警告済みの蓄積には再警告せず
閾値以上の追加の増加で再発動する）が、原位置と新規展開先の双方で
仕様通りに動作することを確認した。

さらに、その閾値ポリシーについて、モードとベースライン入力の
全パラメータ化、平均からの導出と下限の適用、データ不足時の
フォールバック、利用者指示の優先、初回ヒアリングと暫定運用の
宣言、実効閾値と出所の変数ストアへの記録が、原位置と新規展開先の
双方で仕様通りに動作することを確認した。

さらに v1.2.1 の第2トリガー（深夜）について、トリガーの OR 構造の
宣言、深夜の時刻の config パラメータ化（既定23）と現在地の
ローカル時刻による判定の明記、分岐ごとの重複抑制（深夜は一夜に
一度まで）の状態記録、深夜トリガーの発動規則の挙動が、原位置と
新規展開先の双方で仕様通りに動作することを確認した。
