# 挙動確認結果（verify/RESULTS.md）

検証ハーネス `verify/verify.py`（Python 標準ライブラリのみ。jsonschema が
利用可能な環境では JSON Schema 検証に併用する）による確認結果。
バンド導出の閾値はすべて `dbm_link.json` から実行時に読み込んでおり、
ハーネス側には固定値を持たない。

## 実行1：パッケージ原位置での検証

`python3 verify/verify.py` → **20 checks, 20 passed, 0 failed**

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

## 実行2：新規デプロイの模擬

パッケージ一式を一時ディレクトリへコピーし、install.md の手順を機械的に
たどった：`config.example.json` から `config.json` を作成し、保存先パスを
展開先に合わせて設定したうえで、展開先コピーの `verify/verify.py` を
展開先の `dbm_link.json` に対して実行した。

→ **20 checks, 20 passed, 0 failed（RESULT: ALL CHECKS PASSED）**

## 結論

定義 JSON のスキーマ適合、変数ストアの統合規律（部分更新での他フィールド
保持、欠落・破損時の固定スキーマ再作成）、および疲労バンド導出の全ケースが、
原位置と新規展開先の双方で仕様通りに動作することを確認した。
