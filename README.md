# ComfyUI-Preview-Enhancer

[English](README.en.md)

Preview Image と Save Image のノードメニューから、出力した画像を開いて細部を確認する ComfyUI 拡張です。ワークフローにノードを追加する必要はありません。

## 導入と使い方

1. [GitHub Releases](https://github.com/umisetokikaze/ComfyUI-Preview-Enhancer/releases) の Assets にあるバージョン付き ZIP を `ComfyUI/custom_nodes/` に展開し、`ComfyUI/custom_nodes/ComfyUI-Preview-Enhancer/__init__.py` がある配置にします。追加の Python パッケージやビルドは不要です。
2. ComfyUI を再起動し、ブラウザーを再読み込みします。
3. 既存のワークフローを実行し、Preview Image または Save Image のノードメニューから **Inspect original image** を選びます。
4. **Fit** で画像全体を確認し、**1:1** で画像の 1 ピクセルを画面の 1 物理ピクセルに合わせます。表示領域に収まらない部分はスクロールで確認できます。バッチ出力は前後のボタンで切り替えます。Esc で閉じます。

ComfyUI の設定で **Preview Enhancer** を検索すると、有効化、開いたときの倍率、ピクセル補間を設定できます。削除するには、上記の拡張フォルダーを外して ComfyUI を再起動し、ブラウザーを再読み込みします。

Git を使う場合は、GitHub の **Code** から URL をコピーし、`ComfyUI/custom_nodes/` 内でこのリポジトリを clone してください。更新時はそのフォルダーで `git pull --ff-only` を実行し、再起動・再読み込みします。

### ComfyUI-Manager から導入する場合

Comfy Registry 公開後は、Manager のカスタムノードの **Node Pack** 一覧で **preview-enhancer** を検索してインストールできます。この拡張で増えるのは既存ノードのメニュー項目です。ワークフローに追加するノードはありません。Manager で導入したものは Manager から更新・削除してください。

## 通信量と表示品質

標準の画像形式設定が空なら、Preview Image と Save Image は元の PNG を配信します。Nodes 2.0 の縮小設定が有効な場合、受信後にブラウザーが表示用の縮小画像を作ります。実測では 2,048 × 1,536 px の原画から 1,024 × 768 px の表示用画像が作られました。ノード内で常に原画を使いたい場合は、標準設定の **Downscale large image previews** をオフにできます。必要な画像だけ確認する場合は、拡張の等倍表示を使えます。JPEG や WebP を指定している環境では、閲覧時に元ファイルを取得することで再圧縮による劣化を避けられます。原画が大きい場合は、その転送とブラウザーでのデコードに時間とメモリを使います。

サンプリング中の経過画像は別経路です。モデルから得た潜在表現をプレビュー用にデコードし、WebSocket で送ります。経過画像の設定とバージョン別の描画経路は [ソース調査](RESEARCH.md)、再現条件と費用は [比較実測](MEASUREMENTS.md) にまとめています。

## 対応環境とテスト

ComfyUI 0.47.0 と指定 Frontend 1.61.13 の組み合わせで、640 × 384 px と 2,048 × 1,536 px の Preview Image / Save Image を CPU 実行し、Chromium から原画を開いて確認しました。Preview Image の一時ファイルはサーバーで削除されることがあります。保存後も参照したい画像には Save Image を使用してください。

単体テストは拡張のルートで `node --test` を実行します。テスト用依存関係とコマンドは [実サーバー・合成潜在画像の検証](verification/README.md) と [描画・通信ベンチマーク](MEASUREMENTS.md) に記載しています。

## コントリビュート・リリース

不具合報告と機能提案は [GitHub Issues](https://github.com/umisetokikaze/ComfyUI-Preview-Enhancer/issues) で受け付けます。日本語・英語のどちらでも投稿できます。[貢献ガイド](CONTRIBUTING.md) · [変更履歴](CHANGELOG.md) · [メンテナー向け公開手順](RELEASING.md)

## ライセンス

[MIT License](LICENSE)
