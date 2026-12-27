# 検証結果（verify/RESULTS）

`verify/verify.py` の実行結果です。閾値・パラメータはすべて `cardsui.json` から
読み取り、クライアント側の関数（`client/deck.js`）は Node.js 上で実際に実行して
検証しています。ハードコードされた期待値で誤魔化す検証は含まれていません。

実施環境で全項目に合格し、まっさらな場所へコピーした展開シミュレーションでも
同じ結果（22/22）を確認済みです。

## 項目別結果

- cardsui.json vs schemas/cardsui.schema.json (jsonschema) — PASS
- config.example.json vs schemas/cardsui-config.schema.json (jsonschema) — PASS
- privacy scan: 導入者の個人情報（氏名・プリファレンスの文言・判定基準の
  マーカー・実在の Space 名/slug）がパッケージ内に含まれていないこと — PASS
- config_bindings が利用者固有の値をすべて config へ結び付けていること — PASS
- deck.js palette: 通常カードの色がアクセントカラーに従うこと
  （2色のアクセントで異なるパレットが導出され、混合比が定義通り） — PASS
- deck.js palette: 重要カード／リマインダーカードのパレットは
  アクセントカラーに依存しないこと — PASS
- deck.js truncation: 文字数制限がコードポイント単位で描画側に適用され、
  省略符号が付くこと — PASS
- deck.js deck: 重要カード優先・締切順の並び替えと、構築時の制限適用 — PASS
- deck.js decisions: 提案カードのスワイプ意味論（右＝承認／左＝却下） — PASS
- deck.js decisions: 追加指示がスワイプ方向より優先されること（提案） — PASS
- deck.js decisions: 追加指示付きリマインダーは完了にならず再通知になること — PASS
- deck.js results: 結果行が config のラベルと定義の意味色で組み立てられること — PASS
- deck.js config override: ラベル・制限・進捗表記が config で書き換わること — PASS
- deck.js cards: 生の改行を含むカード文字列が拒否されること — PASS
- parity: 定義ファイル側の制限値・形状・パレット混合比・意味色が
  現行仕様の値と一致すること — PASS（4項目）
- parity: deck.js 内の定数が定義と一致すること — PASS
- spaces: 提案 Space のリファレンス実装が契約アクションをすべて備えること — PASS
- spaces: リマインダー Space のリファレンス実装が契約アクションをすべて
  備え、追加指示の例外を強制すること — PASS

合計：22 checks, 22 passed, 0 failed — RESULT: ALL CHECKS PASSED

## 検証の範囲について

- 本検証は、定義の解釈可能性と関数の挙動を対象とします。実機のブラウザ上での
  見た目（フォントの当たり方等）は、導入先での実機確認が別途必要です。
- Space のリファレンス実装（TypeScript）は、契約アクションの存在と意味論の
  構造を確認しています。実行環境への組み込みは導入先のホストが行います。
