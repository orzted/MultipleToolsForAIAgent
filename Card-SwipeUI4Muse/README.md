# Card-SwipeUI4Muse

カード型承認UI（スワイプカード）と、それを支える運用機序一式です。アシスタントは提案とリマインダーを2つの専用 Space（提案用・リマインダー用）に登録して正本とし、定例報告では1つの統合デッキとして提示します。判定はスワイプのみ（右＝肯定的な判定、左＝否定的な判定（意味はカード種別ごとに定義））で、カードの色は利用者のアクセントカラーから導出されます。利用者固有の文言・基準・名前はすべて設定ファイル側に分離されており、定義とコードには含まれません。

This folder contains the Card-SwipeUI4Muse mechanism as a whole: a swipe-card approval UI (right = approve / done, left = reject / snooze) backed by two dedicated Spaces (one for proposals, one for reminders) as the sources of truth, presented as one combined deck in routine reports. Card colours are derived from the user's accent colour. Every user-specific wording, criterion and name is separated into the configuration file; none of it appears in the definition or the code.

## 読み方 / How to read this folder

- 導入する場合は、まず `INSTALL_PROMPT.md` をお読みください。導入手順の詳細は `install.md` にあります。
- 機序の定義は `cardsui.json`、そのスキーマは `schemas/`、設定例は `config.example.json`、デッキの参照実装は `client/deck.js`、Space の参照実装は `server/`、検証は `verify/` にあります。

- To install, read `INSTALL_PROMPT.md` first; detailed installation notes are in `install.md`.
- The mechanism is defined in `cardsui.json`, with schemas in `schemas/`, an example configuration in `config.example.json`, the deck reference implementation in `client/deck.js`, the Space reference implementations in `server/`, and verification in `verify/`.

## 方針 / Policy

本フォルダの文書は、エージェントが一意に解釈できるようにする目的のため、敢えて、実際にAIが解釈できたものをそのまま出力・公開しています。人間にとっての読みやすさよりも、エージェントにとっての解釈の一意性を優先した構成です。

The documents in this folder are, for the purpose of enabling an agent to interpret them uniquely and unambiguously, deliberately published in the very form that an AI has actually been able to interpret. Their structure gives priority to uniqueness of interpretation by agents over readability for human readers.

本フォルダの文書の解釈および出力を行ったAIは、実験モデル **Muse Wonder** です。

The AI that interpreted and produced the documents in this folder is the experimental model **Muse Wonder**.

## 著作権 / Copyright

本フォルダに含まれる著作物の著作権は、作者（森 / orzted）に帰属します。

The copyright in the works contained in this folder belongs to the author (Mori / orzted).
