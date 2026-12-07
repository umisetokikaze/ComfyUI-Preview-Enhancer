# ComfyUI Preview Enhancer

ノードのプレビューでは見づらい細部を、元の PNG で確認できます。いつものワークフローで **Preview Image** または **Save Image** を右クリックすると、原画を**等倍（1:1）**で開けます。

[インストール](#インストール) · [English](README.md)

<a href=".github/assets/preview-node.png"><img src=".github/assets/preview-node.png" width="350" alt="使用前。Save Image ノードに収まった渦巻きの全景。"></a> <a href=".github/assets/original-inspector.png"><img src=".github/assets/original-inspector.png" width="350" alt="使用後。渦巻きの中心をインスペクターで物理ピクセル等倍に表示。"></a>

どちらも同じ 2,048 × 1,536 px の PNG です。**1:1** では画像の 1 ピクセルが画面の 1 物理ピクセルに対応します。

## インストール

1. [v0.1.0 の配布 ZIP](https://github.com/umisetokikaze/ComfyUI-Preview-Enhancer/releases/download/v0.1.0/ComfyUI-Preview-Enhancer-v0.1.0.zip) をダウンロードし、`ComfyUI/custom_nodes/` に展開します。
2. `ComfyUI/custom_nodes/ComfyUI-Preview-Enhancer/__init__.py` があることを確認し、ComfyUI を再起動してブラウザーを再読み込みします。

## 画像を確認する

ワークフローを実行し、出力ノードを右クリックして **Inspect original image** を選びます。

- **Fit** で画像全体、**1:1** で等倍表示に切り替えます。スクロールすると別の部分を確認できます。
- **Pixelated** で補間を切り替えます。バッチ出力では **Previous** と **Next** で前後の画像に移れます。
- **Esc** でグラフに戻ります。初期倍率は設定で **Preview Enhancer** を検索して変更できます。

原画は開いたときに選んだファイルだけを取得します。サンプリング途中の画像には ComfyUI 標準のプレビュー設定が適用されます。

ComfyUI 0.47.0、Frontend 1.61.13、Chromium で動作を確認しています。

[比較実測](MEASUREMENTS.md) · [プレビューの仕組み](RESEARCH.md) · [貢献ガイド](CONTRIBUTING.md) · [MIT ライセンス](LICENSE)
