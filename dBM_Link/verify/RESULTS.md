# 挙動確認結果（verify/RESULTS.md）

検証ハーネス `verify/verify.py`（Python 標準ライブラリのみ。jsonschema が
利用可能な環境では JSON Schema 検証に併用する）による確認結果。
バンド導出の閾値はすべて `dbm_link.json` から実行時に読み込んでおり、
ハーネス側には固定値を持たない。

v1.1.0 では、任意機能「アクティビティ・パフォーマンス分析」
（`activity_analysis` 節）の整合確認が加わり、検証項目は全30件となった。
その後、アクティビティのデータ源優先順位（3段）と主データ源の
プラットフォーム相当（iOS / Android）の宣言確認が加わり、全33件となった。

## 実行1：パッケージ原位置での検証

`python3 verify/verify.py` → **33 checks, 33 passed, 0 failed**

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

## 実行2：新規デプロイの模擬

パッケージ一式を一時ディレクトリへコピーし、展開先コピーの
`verify/verify.py` を展開先の `dbm_link.json` に対して実行した。

→ **33 checks, 33 passed, 0 failed（RESULT: ALL CHECKS PASSED）**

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
