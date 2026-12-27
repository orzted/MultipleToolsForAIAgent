# 導入パッケージ：カード型承認UI＋定例報告デッキ機序（Card-SwipeUI4Muse）

**目的**：このパッケージ1つで、初期状態のアシスタントが、利用者への提案と
リマインダーをスワイプカード（右＝肯定的な判定、左＝否定的な判定（意味はカード種別ごとに定義））で提示し、
2つの専用 Space（提案用・リマインダー用）に登録して正本とし、定例報告では
1つの統合デッキとして提示し、判定を読み戻して後続処理まで行う機序一式を
再現できるようにする。

**読み手への指示**：以下を順に実装すること。機械可読な定義はすべて JSON で
記述してある。**挙動の正本は `cardsui.json`** であり、本文の文章と
`cardsui.json` が食い違う場合は `cardsui.json` に従うこと。利用者固有の値
（文言、判定基準、Space 名、報告時刻等）はすべて `config.example.json` の
パラメータであり、本文・JSON の中に個人固有の値を書き込まないこと。

- パッケージ版数：v1.0.0
- 同梱ファイル：
  - `install.md`（本書）
  - `INSTALL_PROMPT.md` — 導入プロンプト
  - `README.md` — 読み方・方針・著作権
  - `cardsui.json` — 統合定義（挙動の正本）
  - `schemas/cardsui.schema.json` — `cardsui.json` の JSON Schema
  - `schemas/cardsui-config.schema.json` — 設定ファイルの JSON Schema
  - `config.example.json` — 設定値一式（デプロイ時にコピーして編集する）
  - `client/deck.js` — デッキの参照実装（関数化された中核ロジック＋描画）
  - `server/proposals-space.ts` — 提案 Space の参照実装（関数化）
  - `server/reminders-space.ts` — リマインダー Space の参照実装（関数化）
  - `verify/verify.py` — 挙動検証ハーネス（Node.js があれば中核関数を実行検証）
  - `verify/RESULTS.md` — 検証結果
- 構成物：
  1. 提案 Space とリマインダー Space（正本は Space 側、同期はアシスタント介在）
  2. 統合デッキの描画（カード色はホストのアクセントカラーから導出）
  3. 定例報告（朝・夕など）への統合デッキ組み込み
  4. 読み戻しプロトコル（判定一覧・承認分の即時実行・追加指示の処理・
     カレンダー反映状況の報告）

## 1. 設定

1. `config.example.json` を `config.json` にコピーし、利用者の値に書き換える。
   プレースホルダのまま残っている項目があってはならない。
2. 文言はすべて config から取る。定義・コード側に利用者の文言を直書きしない。

## 2. Space の作成

`server/proposals-space.ts` と `server/reminders-space.ts` の関数群を、
導入先の Space ランタイムに合わせて組み込む。アクション名と意味論は
`cardsui.json` の `spaces_contract` が正である。

## 3. デッキの描画

`client/deck.js` の `renderDeck` を使う。中核ロジック（パレット導出・
切り詰め・並び替え・判定適用・結果行構築）は関数として分離されており、
ブラウザ外でも実行できる。カード文字列に生の改行を含めてはならない。

## 4. 運用

- カードは提示前に必ず対応する Space へ登録する。
- 提示前に両 Space の記録を確認し、判定済みの項目を未判定として再掲しない。
- 読み戻しの手順は `cardsui.json` の `readback_protocol` の通り。
- メール下書きを提案するカードには下書き本文を載せない（要約のみ）。
- カレンダーへの登録は、対応するカードの承認がある場合に限る。

## 5. 導入後の確認チェックリスト

- [ ] `cardsui.json` が `schemas/cardsui.schema.json` に適合する。
- [ ] `config.json` が `schemas/cardsui-config.schema.json` に適合し、
      プレースホルダが残っていない。
- [ ] `verify/verify.py` が全項目合格する。
- [ ] アクセントカラーを変えると通常カードの色が変わることを目視確認した。
- [ ] テストデッキ（提案＋リマインダー混在）で、判定・追加指示・結果表示が
      定義通りに動くことを確認した。
