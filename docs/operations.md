# 運用とデプロイ

## Docker Compose

本リポジトリには `Dockerfile` と `compose.yaml` を用意しています。サーバーに Docker Engine / Compose v2 をインストールし、リポジトリのルートに秘密の `.env` を用意して実行します。

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 bot
```

HSS 時間割機能を Docker で使う場合は、`.env` の `INSTALL_HSS=true` に変更してから `docker compose up -d --build` を実行し、HSS.py をイメージへ追加します。このオプションはビルド時の設定です。通常の Bot のみを使う場合は `false` のままで構いません。

更新時はレビュー済みの commit を取得してから `docker compose up -d --build --remove-orphans` を実行します。停止は `docker compose down` です。Bot の実行データは `bot-data`、ローテーションログは `bot-logs` という名前付き volume に保持されます。`docker compose down -v` は両方の volume を消去するため、必要性を確認してから実行してください。

## ログの確認

アプリケーションログは標準出力/標準エラーと `/app/logs/gakuseibot.log` に出力されます。Docker 環境では次のコマンドを使います。

```bash
# コンテナ標準出力
docker compose logs --tail=200 -f bot

# 現在のログファイル
docker compose exec bot sh -c 'tail -n 200 /app/logs/gakuseibot.log'

# ローテーション済みログの一覧
docker compose exec bot sh -c 'ls -lh /app/logs'
```

ログレベル・ファイル出力・ローテーションサイズは `.env` の `LOG_LEVEL`、`LOG_FILE`、`LOG_MAX_BYTES`、`LOG_BACKUP_COUNT` で調整します。ファイル出力を無効にする場合は `LOG_FILE=` とします。ログを外部へ共有する際は、token、API key、個人情報が含まれていないことを確認してください。

## GitHub Actions による VPS デプロイ

`.github/workflows/deploy.yml` は `main` への push または手動実行時に動作します。GitHub Actions の repository Secrets に次の値を登録してください。

| Secret | 用途 |
| --- | --- |
| `SERVER_IP` | デプロイ先ホスト名または IP アドレス |
| `SSH_USER` | SSH 接続ユーザー |
| `SSH_KEY` | デプロイ用 SSH 秘密鍵 |

リモートサーバー上にリポジトリを `~/gakuseiBOT` として配置し、同ディレクトリに `.env` を安全に作成しておく必要があります。Workflow は `main` のコードを取得して Compose イメージをビルドし、サービスを更新します。初回は事前にサーバー側で Git、Docker Engine、Docker Compose v2、SSH 鍵認証を準備してください。

## 障害時の確認

1. `docker compose ps` でコンテナが再起動を繰り返していないか確認します。
2. `docker compose logs --tail=200 bot` と `/app/logs/gakuseibot.log` で起動・実行エラーを確認します。
3. 利用者から報告された処理 ID（`TX-XXXXXXXX`）で該当エラーを検索します。
4. Discord Developer Portal の token、intents、Bot 権限、チャンネル ID を確認します。
5. HSS を利用する場合は、HSS token の有効性、学校 ID、学年・クラス番号、ネットワーク接続、追加依存関係を確認します。

token をログへ出力する修正は行わないでください。秘密情報を誤って公開した場合は、該当 token を無効化して再発行します。

## 自動メンテナンス PR と自動マージ

`.github/workflows/auto-code-fix-pr.yml` は `main` への push、毎週の定期実行、手動実行で動作します。Ruff の安全な自動修正・フォーマット、Python テスト、ドキュメント生成/ビルド、標準および HSS 有効 Docker イメージのビルドを実施し、差分がある場合だけ専用ブランチから PR を作成または更新します。検査に失敗した PR は draft のまま残します。

自動作成 PR の CI を承認待ちにせず実行し、自動マージまで進めるには、Repository Settings → Secrets and variables → Actions → Repository secrets に `AUTOMATION_PAT` を登録してください。

- Fine-grained personal access token を使用し、対象 repository は `gakuseiBOTv2-Beta` のみに限定します。
- Repository permissions: `Contents: Read and write`、`Pull requests: Read and write`。
- token の値はソースコード、Issue、PR本文、ログに書かず、Repository secret にだけ保存します。

`AUTOMATION_PAT` が未設定の場合は既定の `GITHUB_TOKEN` にフォールバックしますが、GitHub の設定によっては Bot 作成 PR のワークフローが承認待ちになります。その場合、自動マージは進みません。

`.github/workflows/auto-merge-maintenance-pr.yml` は自動メンテナンス PR の head SHA を照合し、Python CI とドキュメント CI の両方、および全 commit checks が成功した場合だけ squash merge します。失敗・保留・draft・新しい未検証 commit がある場合はマージしません。管理者バイパスも使用しません。
