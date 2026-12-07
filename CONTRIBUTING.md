# Contributing / コントリビューション

Issues and pull requests are welcome in English or Japanese.

Issue・プルリクエストは日本語でも英語でも歓迎します。

## Report a problem / 不具合を報告する

Use the bug report form. Include the extension version or commit, ComfyUI and frontend versions, browser, affected node, steps, and expected and observed behavior. A minimal workflow or a screenshot helps when it can be shared publicly.

不具合フォームに、拡張のバージョンまたはコミット、ComfyUI とフロントエンドのバージョン、ブラウザー、対象ノード、再現手順、期待した結果と実際の結果を記載してください。公開できる最小ワークフローやスクリーンショットがあれば添付してください。

## Test a change / 変更を確認する

Run the unit tests from the extension directory with Node.js. 追加のパッケージを入れずに、拡張フォルダーで単体テストを実行できます。

```bash
npm test
```

For changes to the node menu, image loading, or the viewer, exercise the affected behavior in ComfyUI. For rendering or transfer claims, include the inputs, settings, and measured results.

メニュー・画像取得・ビューアーの変更は実際の ComfyUI でも確認してください。描画や転送に関する計測結果を添える場合は、入力と設定を記載してください。

- [Installation and usage / 導入と使い方](README.md)
- [Real-host checks / 実サーバーでの検証](verification/README.md)
- [Rendering and transfer benchmark / 描画と転送の計測](MEASUREMENTS.md)

## Open a pull request / プルリクエストを出す

Describe the user-visible change and what you ran to verify it. Link a related issue if there is one.

ユーザーに見える変更と、実施した確認を書いてください。関連する Issue があればリンクしてください。
