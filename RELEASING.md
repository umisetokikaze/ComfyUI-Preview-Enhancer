# 公開手順

## GitHub リポジトリの初期設定

公開先は `umisetokikaze/ComfyUI-Preview-Enhancer`。初回公開時にこの名前で空のリポジトリを作り、ローカルの `main` を push します。リポジトリの設定は次を目安にします。

| 設定 | 値 |
| --- | --- |
| Description | Inspect original Preview Image and Save Image outputs at device-pixel resolution in ComfyUI. |
| Topics | `comfyui`, `comfyui-custom-nodes`, `image-preview` |
| Default branch | `main` |
| Issues | 有効。New issue に不具合・機能提案のフォームが表示されます。 |
| Actions | GitHub 公式 Actions が使用できること。CI は読み取り、ドラフト作成ジョブだけがリリース作成用の `contents: write` を要求します。 |

## GitHub Releases

1. `pyproject.toml` の `project.version` と `CHANGELOG.md` を更新します。バージョンは Registry と共通の `X.Y.Z` 形式です。
2. テストとローカルビルドを実行します。ビルダーには Python 3.11 以降が必要です。ZIP は `custom_nodes/` に直接展開できる構成です。

   ```bash
   npm test
   python scripts/build_release.py --tag v0.1.0
   (cd dist && sha256sum --check *.zip.sha256)
   ```

3. 公開対象のコミットで CI の `validate` が成功したら、そのコミットにタグを付け、ドラフトを作ります。下の例では対象コミットをチェックアウト済みとします。初回は `release.yml` がデフォルトブランチにあることを確認します。

   ```bash
   git tag v0.1.0
   git push origin v0.1.0
   gh workflow run release.yml --ref v0.1.0
   ```

4. GitHub Releases のドラフトで、変更履歴、タグ、ZIP、SHA256 を確認し、**Publish release** を押します。2回目以降は例のタグを新しいバージョンに置き換えます。

## Comfy Registry と Manager

Registry に公開すると、Manager から Node Pack 名 `preview-enhancer` でインストールできます。GitHub Release と Registry はそれぞれ独立した公開操作です。

登録済みの Publisher ID は `umisetokikaze` です。`pyproject.toml` の `PublisherId` にも同じ ID を設定しています。Registry に公開する際は、この Publisher の管理画面で発行した publishing API key を使います。[Publisher とキーの作成](https://docs.comfy.org/registry/publishing) · [メタデータ仕様](https://docs.comfy.org/registry/specifications)

公開対象タグのクリーンなチェックアウトで以下を実行します。開発用の仮想環境に `comfy-cli==1.29.0` をインストールした構成で確認しています。

```bash
comfy node validate
comfy node pack
unzip -Z1 node.zip
```

`node.zip` の直下には `__init__.py`、`pyproject.toml`、`web/`、`LICENSE`、`INSTALL.md`、`CHANGELOG.md` が入ります。GitHub Releases の ZIP は同じ配布ファイルを1階層のフォルダーにまとめます。CLI 1.29.0 の `validate` はソース全体を検査するので、上流の画像ハンドラーを単独で計測する `benchmark/measure.py` に S102 の警告が出ます。このベンチマークは `.comfyignore` で配布対象から外しています。

公開するときに `comfy node publish` を実行し、プロンプトで Registry キーを入力します。公開後は Registry 上のバージョンを確認し、空の ComfyUI 環境で Manager の Node Pack 検索、インストール、再起動、ノードメニュー表示を確認してください。[Manager の Node Pack 操作](https://docs.comfy.org/manager/pack-management)

GitHub Actions から登録する場合は、リポジトリの Actions secret `REGISTRY_ACCESS_TOKEN` に Publisher の publishing API key を設定し、GitHub Release の公開後に `gh workflow run registry.yml --ref v0.1.0` を実行します。このワークフローはタグから生成した ZIP を GitHub Release から取り寄せた ZIP と照合してから、同じ内容を Registry に送信します。ローカル CLI と Actions は、一方だけで公開できます。
