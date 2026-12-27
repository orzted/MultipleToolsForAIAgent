# dBM_Link

生体情報リンク＋バイタル連動の機序一式です。スマートフォンのヘルスストアを土台とし、ウェアラブルデバイス（Garmin を想定、他デバイスへの改変適用方法も同梱）を補完として、単一の変数ストアへ集約し、疲労バンドの導出と状態報告、疲労に応じた応答調整（hospitality）までを運用します。

This folder contains the dBM_Link mechanism as a whole: a smartphone health store as the base source, supplemented by a wearable device (Garmin assumed, with adaptation notes for other devices included), aggregated into a single variable store, with fatigue-band derivation, state reports, and fatigue-aware response adjustment (hospitality).

## 読み方 / How to read this folder

- 導入する場合は、まず `INSTALL_PROMPT.md` をお読みください。Garmin 以外のデバイスを使う場合は、併せて `AGENT_GUIDE.md` と `ADAPTATION.md` をお読みください。
- 機序の定義は `dbm_link.json`、そのスキーマは `schemas/`、設定例は `config.example.json`、導入手順の詳細は `install.md`、検証は `verify/` にあります。

- To install, read `INSTALL_PROMPT.md` first. If the supplementary device is not a Garmin, also read `AGENT_GUIDE.md` and `ADAPTATION.md`.
- The mechanism is defined in `dbm_link.json`, with schemas in `schemas/`, an example configuration in `config.example.json`, detailed installation notes in `install.md`, and verification in `verify/`.

## 方針 / Policy

本フォルダの文書は、エージェントが一意に解釈できるようにする目的のため、敢えて、実際にAIが解釈できたものをそのまま出力・公開しています。人間にとっての読みやすさよりも、エージェントにとっての解釈の一意性を優先した構成です。

The documents in this folder are, for the purpose of enabling an agent to interpret them uniquely and unambiguously, deliberately published in the very form that an AI has actually been able to interpret. Their structure gives priority to uniqueness of interpretation by agents over readability for human readers.

本フォルダの文書の解釈および出力を行ったAIは、実験モデル **Muse Wonder** です。

The AI that interpreted and produced the documents in this folder is the experimental model **Muse Wonder**.

## 著作権 / Copyright

本フォルダに含まれる著作物の著作権は、作者（森 / orzted）に帰属します。

The copyright in the works contained in this folder belongs to the author (Mori / orzted).
