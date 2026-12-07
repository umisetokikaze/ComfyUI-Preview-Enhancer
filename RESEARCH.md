# ComfyUI の画像プレビュー調査

2026年12月7日に ComfyUI 本体と公式フロントエンドの上流コードを確認した。本体 HEAD は `237920dcce5b5c100e91789f9058c486ceeb60cc`。本体が同梱指定するフロントエンドは `1.61.13`（`bbd4f88a9dd8e0f91d7b027d3f44b578b170e560`）。フロントエンド HEAD は `2256a2f9289b4a9337cf312513c872afaae9b139`（`package.json` 上は `1.62.0`）。以下はコード上の挙動。負荷と画質の測定は別途行う。 [本体の依存関係][core-pin] · [同梱版][front-pin] · [フロントエンド HEAD][front-head]

## ① 生成・転送

| 画像 | 生成元 | ブラウザへの経路 |
| --- | --- | --- |
| 完成画像 | `SaveImage` がバッチの各画像を PNG で `output` に保存する。保存時の `compress_level` は 4。 | ノードの `ui.images` に `filename`、`subfolder`、`type: output` を返す。ブラウザは `executed` イベントの出力情報から HTTP で画像を取得する。 [ノード本体][save] · [実行結果の通知][executed] |
| 一時プレビュー | `PreviewImage` は同じ保存処理を継承し、PNG を `temp` に保存する。`compress_level` は 1。元の画像寸法で書き出す。 | 同じ `ui.images` と HTTP の経路を使う。`type: temp` が参照先を指定する。起動時に `temp` のファイルが清掃されるため、過去の参照が解決できない場合がある。 [一時画像ノード][temp] · [起動時の処理][core-start] · [一時ファイルの清掃][temp-cleanup] · [アセット有効時の清掃][assets-temp-cleanup] |
| 生成中のライブプレビュー | KSampler 系は `latent_preview.prepare_callback` を組み込む。デノイズ中の `x0` を Latent2RGB または TAESD 系で簡易デコードし、先頭サンプルのプレビューを作る。 | 進捗フックから JPEG を WebSocket で配信する。Pillow が縦横比を保って最大辺を制限し、品質 95 でエンコードする。通常のファイル出力や `/view` による取得はこの経路に含まれない。 [KSampler][ksampler] · [潜在画像のデコード][latent] · [進捗コールバック][callback] · [WebSocket エンコード][ws-encode] |

`/view` と `/api/view` は `filename`・`subfolder`・`type` を受け取り、ファイルを返す。`preview=webp;50` や `preview=jpeg;80` は、リクエストごとに Pillow で開いて指定品質で再エンコードする。品質の既定値は 90。縮小処理はなく、変換済みデータのサーバー側キャッシュや `ETag` の付与もこの分岐にはない。`preview` と `channel` を省略した通常画像は `FileResponse` で配信し、`Last-Modified` と `ETag` が使える。 [変換分岐][view-convert] · [原本の応答][view-file] · [ルート登録][route-registration]

ライブの旧形式はネットワークバイト順の 32 ビット整数で `[イベント種別 1][画像形式]` に続けて画像バイトを送る。`supports_preview_metadata` を通知したクライアントには `[イベント種別 4][JSON のバイト数][UTF-8 JSON][画像バイト]` を送り、`prompt_id` と `display_node_id` などで画像の帰属を特定する。公式クライアントは種別 4 を `b_preview_with_metadata` に変換し、互換用に同じ画像の `b_preview` も発火する。種別 1 の `b_preview` には画像の `Blob` だけが入る。両方を購読する場合、種別 4 の重複処理に注意が要る。 [旧形式を選ぶ条件][legacy-hook] · [メタデータ配信][progress] · [受信側のデコード][ws-decode]

## ② キャッシュ・表示

- 実行キャッシュはノードの計算結果と `ui` の出力情報を再利用する。キャッシュからも `executed` を通知し、履歴に出力参照を残せる。そのため `executed` の受信だけでは、PNG が今回新規作成されたかは分からない。`--force-output-rerun` では対象の出力ノードを再実行できる。 [キャッシュ判定][cache] · [キャッシュ済み UI の配信][cached-ui] · [履歴の組み立て][history] · [履歴 API][history-route]
- フロントエンドは実行 ID をノードの locator ID に変換して `nodeOutputStore` に出力を保持し、拡張向けの `app.nodeOutputs` にも反映する。ローカルの標準表示では出力オブジェクトごとに `rand` を保持し、URL を変化させて古いブラウザキャッシュを回避する。ライブ用に共有管理された Blob URL があるとき、Canvas の `getNodeImageUrls` はそれを優先する。フレームが更新された際は参照を解放し、ノード状態から取り除く。 [イベント連携][app-events] · [URL 組み立て][node-urls] · [ライブ URL の寿命][blob-lifecycle]
- Canvas の描画では `onDrawBackground` が出力の更新を検出し、`new Image()` で読み込んだ要素を `node.imgs` に保持する。静止画のプレビューウィジェットは `drawImage` でノード上の領域に描く。小さな描画領域にも原寸のデコードが発生しうる。 [描画の起点][canvas-dispatch] · [画像の読み込み][canvas-load] · [描画処理][canvas-draw]
- Nodes 2.0（Vue）は結果項目からプレビュー URL を解決し、ノード上の `<img>` に表示する。HDR や明示的な `previewUrl` を持つ結果には専用の URL 選択がある。調査した両版で、対象となるギャラリー画像を既定で Worker により取得・デコードして長辺最大 1024 px の WebP にし、URL と最大辺で最大 128 件の結果をメモリに保持する。取得元が原寸ならネットワーク転送も原寸で、縮小は受信後に行う。Worker はアニメーションを縮小せず、ストアは `blob:` URL をそのまま渡す。設定定義の `versionAdded` は `1.62.0` だが、同梱版 `1.61.13` のタグにも設定と実装が含まれる。 [結果の URL 選択][result-url] · [Vue の描画][vue-render] · [縮小設定][downscale-setting] · [同梱版の縮小設定][downscale-setting-bundled] · [設定の適用][vue-downscale] · [メモリキャッシュ][downscale-cache] · [Worker][downscale-worker]
- Vue のライブプレビューは locator ID に紐づく Blob URL をストアから読み取り、ノードが折りたたまれていなければ最新フレームを表示する。ジョブごとのプレビュー URL は別のストアで保持する。 [Vue のライブプレビュー][vue-live] · [ジョブごとのライブプレビュー][job-preview]

## ③ 設定と拡張の接点

| 設定・API | 確認した挙動 |
| --- | --- |
| `Comfy.PreviewFormat` | 表示用の HTTP URL に `preview` を付ける。設定の既定値は空で、保存 PNG やライブ JPEG の形式を変更しない。 [フロントエンド設定][format-setting] · [クエリ生成][format-param] |
| `Comfy.Execution.PreviewMethod` | `default`、`none`、`auto`、`latent2rgb`、`taesd`。キュー投入時に `extra_data.preview_method` を送り、実行開始時に反映する。`default` は CLI 設定に従う。本体の CLI 既定は `none`、ライブ画像の `--preview-size` 既定は 512。調査した本体では `auto` は Latent2RGB を選び、TAESD の重みがない場合は RGB 係数があれば Latent2RGB にフォールバックする。 [キュー設定][live-setting] · [リクエスト][live-queue] · [ジョブへの適用][live-execution] · [CLI][cli] · [プレビュー方式の選択][latent] |
| `WEB_DIRECTORY`、`app.registerExtension` | カスタムノード配下で公開した JavaScript を `/extensions` 一覧経由でロードできる。拡張からノードや描画処理を差し替えず、設定とメニューを登録できる。 [Web ディレクトリの登録][web-directory] · [拡張一覧][extension-list] · [フロントエンドの拡張登録][register] |
| `getNodeMenuItems(node)` | 同梱版 `1.61.13` で単一ノードのメニューに適用される。Canvas と Vue はどちらも拡張付きの `getNodeMenuOptions` を使う。グループや複数選択のメニューはこのフックの適用範囲外。 [フックの組み込み][menu-hook] · [Canvas 側][canvas-menu] · [Vue 側][vue-menu] · [メニュー互換性][menu-docs] |
| `app.extensionManager.setting.get(id)`、`app.extensionManager.workflow.nodeToNodeLocatorId(node)` | 拡張に公開されている設定とワークフローの入口。locator はルートノードではローカル ID、サブグラフ内では直近のサブグラフ UUID とローカル ID で構成する。記号を含む ID のエンコードもあるので公開メソッドを使う。 [拡張 API 型][extension-api] · [locator 公開箇所][locator] · [locator 形式][locator-format] |

この拡張の表示は、単一ノードのメニューを開いた時点で `app.nodeOutputs` を読み、選択操作を受けてから `api.apiURL` で画像を取得する構成にできる。原寸表示には `preview` と `channel` を付けず、`filename`・`subfolder`・`type` を `URLSearchParams` で組み立てる。縮小や画質の制御は、HTTP の形式・品質指定、クライアント側の画素数削減、ライブ生成時の最大辺という独立した段階にある。 [locator 公開箇所][locator] · [標準の結果 URL][result-url] · [HTTP の画像変換][view-convert] · [ライブ画像のエンコード][ws-encode]

[core-pin]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/requirements.txt#L1
[front-pin]: https://github.com/Comfy-Org/ComfyUI_frontend/tree/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560
[front-head]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/package.json#L1-L5
[save]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/nodes.py#L1669-L1728
[temp]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/nodes.py#L1702-L1744
[core-start]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/main.py#L586-L604
[temp-cleanup]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/app/assets/lifecycle.py#L85-L99
[executed]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/execution.py#L589-L602
[ksampler]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/nodes.py#L1587-L1600
[latent]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/latent_preview.py#L30-L118
[callback]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/latent_preview.py#L120-L146
[view-convert]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/server.py#L599-L665
[view-file]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/server.py#L703-L748
[route-registration]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/server.py#L1340-L1358
[legacy-hook]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/main.py#L463-L492
[progress]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/comfy_execution/progress.py#L205-L240
[ws-encode]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/server.py#L1419-L1497
[ws-decode]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/packages/api-client/src/ComfyApi.ts#L1247-L1281
[cache]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/execution.py#L439-L472
[cached-ui]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/comfy_execution/asset_enrichment.py#L129-L145
[history]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/execution.py#L849-L872
[history-route]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/server.py#L1137-L1155
[app-events]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/scripts/app.ts#L842-L915
[node-urls]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/stores/nodeOutputStore.ts#L151-L239
[blob-lifecycle]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/stores/nodeOutputStore.ts#L417-L489
[canvas-dispatch]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/services/litegraphService.ts#L916-L982
[canvas-load]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/composables/node/useNodeImage.ts#L104-L175
[canvas-draw]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/renderer/extensions/vueNodes/widgets/composables/useImagePreviewWidget.ts#L184-L269
[result-url]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/utils/resultItemUrl.ts#L8-L46
[vue-render]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/renderer/extensions/vueNodes/components/ImagePreview.vue#L94-L117
[downscale-setting]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/platform/settings/constants/coreSettings.ts#L447-L456
[vue-downscale]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/renderer/extensions/vueNodes/components/ImagePreview.vue#L373-L413
[downscale-cache]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/renderer/extensions/vueNodes/stores/imagePreviewStore.ts#L13-L115
[downscale-worker]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/renderer/extensions/vueNodes/utils/downscaleImage.worker.ts#L9-L39
[format-setting]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/platform/settings/constants/coreSettings.ts#L561-L580
[format-param]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/scripts/app.ts#L635-L650
[live-setting]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/platform/queue/settings/queueSettings.ts#L35-L45
[live-queue]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/packages/api-client/src/ComfyApi.ts#L1528-L1546
[live-execution]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/execution.py#L749-L761
[cli]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/comfy/cli_args.py#L120-L136
[web-directory]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/nodes.py#L2289-L2306
[extension-list]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/server.py#L423-L435
[register]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/src/platform/extensions/services/extensionService.ts#L185-L205
[menu-hook]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/src/composables/useContextMenuTranslation.ts#L99-L114
[canvas-menu]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/src/lib/litegraph/src/LGraphCanvas.ts#L8708-L8725
[vue-menu]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/src/components/graph/NodeContextMenu.vue#L99-L132
[menu-docs]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/docs/extensions/node-menu-compatibility.md
[extension-api]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/src/types/extensionTypes.ts#L88-L102
[locator]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/src/platform/workflow/management/stores/workflowStore.ts#L747-L757
[locator-format]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/packages/graph-model/src/nodeIdentification.ts#L131-L159
[downscale-setting-bundled]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/bbd4f88a9dd8e0f91d7b027d3f44b578b170e560/src/platform/settings/constants/coreSettings.ts#L428-L437
[assets-temp-cleanup]: https://github.com/Comfy-Org/ComfyUI/blob/237920dcce5b5c100e91789f9058c486ceeb60cc/app/assets/lifecycle.py#L115-L137
[vue-live]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/renderer/extensions/vueNodes/preview/useNodePreviewState.ts#L9-L48
[job-preview]: https://github.com/Comfy-Org/ComfyUI_frontend/blob/2256a2f9289b4a9337cf312513c872afaae9b139/src/stores/jobPreviewStore.ts
