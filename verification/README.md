# 実サーバーでの検証

ComfyUI 0.47.0（237920d）、同梱指定の Frontend 1.61.13、CPU モードで確認しました。標準ノードだけで完結するため、モデルのダウンロードは不要です。

## 再現

検証用の空ディレクトリを選び、下記の 3 変数を環境に合わせて設定します。`COMFY_PYTHON` は ComfyUI の依存関係をインストール済みの Python です。

```bash
export COMFY_ROOT=/path/to/ComfyUI
export COMFY_PYTHON=/path/to/comfy-venv/bin/python
export SMOKE_ROOT="$(mktemp -d)"
mkdir -p "$SMOKE_ROOT"/{input,user,custom_nodes}
ln -s "$PWD" "$SMOKE_ROOT/custom_nodes/ComfyUI-Preview-Enhancer"
"$COMFY_PYTHON" "$COMFY_ROOT/main.py" --cpu --base-directory "$SMOKE_ROOT" --port 18188
```

同じ変数を設定した別の端末で、拡張のルートから実行します。テスト用 Python は Playwright と Pillow を使用します。`--chromium` で Chromium の実行パスを指定できます。

```bash
python verification/host_smoke.py --input-dir "$SMOKE_ROOT/input"
PYTHONPATH="$COMFY_ROOT" "$COMFY_PYTHON" verification/live_probe.py --cpu
```

`host_smoke.py` はテスト入力から Load Image → Preview Image / Save Image のワークフローを組み、フロントエンドで読み込み、実行キューに投入します。ホストが収集したノードメニューのコールバックを起動し、両出力のファイル種別、元 PNG の全 RGB 画素、DPR 2 の等倍表示、Esc での終了を確認します。Nodes 2.0 と標準の縮小設定を有効にした実ホストで、2,048 × 1,536 px の出力に対してノード内の表示用 Blob は 1,024 × 768 px、拡張で開いた原画は 2,048 × 1,536 px と観測しました。コンテキストメニューを指で開く操作は自動化の対象外です。

## サンプリング途中の画像

`live_probe.py` は固定シードの SD1.5 形式の合成潜在テンソルを、本体の Latent2RGB とメタデータ付き WebSocket エンコーダーに渡し、ソケット送出直前で取り出します。CPU 上の入力形状は 1 × 4 × 64 × 96、Latent2RGB の結果は **96 × 64 px**。標準 preview-size 512 のエンコーダーを通すと **512 × 341 px** になりました。JPEG は **96,183 B**、このメタデータを含むアプリケーションメッセージは **96,235 B**。JPEG 化する直前と同じバイリニア拡大をした画像に対し、RGB の平均絶対誤差は **2.775 / 255** でした。

この条件で転送画像の辺を長くしても、96 × 64 のデコードから新しい細部は得られません。拡張はこの経路を変更しません。学習済みモデルでのサンプリング、TAESD、GPU 使用量、実ネットワークのフレーム間隔は未検証です。
