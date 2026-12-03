# ヘルスチェックと障害検知

## 監視の構成

障害検知は、Bot内部のヘルスチェックと、Botプロセス外部からの死活監視を組み合わせます。

| 監視レイヤー | 実行場所 | 検知できること | 通知先 |
| --- | --- | --- | --- |
| 内部ヘルスチェック | Discord Bot | Gateway状態、SQLite、Supabase接続 | Discordチャンネル / 管理者DM |
| 外部死活監視 | GitHub Actions | Botプロセス停止、ホスト停止、heartbeat途絶 | GitHub Issue / 任意のDiscord Webhook |

外部監視は障害を初めて検知したときと復旧時にDiscord Webhookへ通知できます。Webhook未設定時もGitHub Issueで障害を記録します。

## 内部ヘルスチェック

`cogs/normal/health.py` が既定60秒間隔で次を確認します。

- Discord Gateway: Bot の ready 状態と Gateway latency
- SQLite: 通常時は軽量な読み取り確認を行い、既定900秒ごとに `PRAGMA quick_check` で整合性を検査
- Supabase: `ops_heartbeat` への runtime heartbeat 書き込み

SQLiteの完全性検査は初回と既定15分ごとに実行し、その間は接続確認だけを行います。DB全体を走査する検査が毎分実行されないため、DBが大きくなった場合のI/O負荷を抑えます。異常は既定で2回連続してから通知します。同一コンポーネントの通知は復旧まで抑制し、正常に戻った時点で復旧通知を送信します。未設定の Supabase は監視対象外です。

## 設定

`.env` に必要な値を追加します。

| 変数 | 既定値 | 説明 |
| --- | --- | --- |
| `HEALTH_ALERT_CHANNEL_ID` | 空欄 | 障害・復旧通知を送信する Discord テキストチャンネル ID |
| `HEALTH_ADMIN_USER_IDS` | 空欄 | DM通知先の管理者ユーザーID。複数指定はカンマ区切り |
| `HEALTH_CHECK_INTERVAL_SECONDS` | `60` | 監視間隔。30秒未満は既定値に戻す |
| `HEALTH_FAILURE_THRESHOLD` | `2` | 通知を出すまでの連続失敗回数 |
| `HEALTH_SQLITE_FULL_CHECK_INTERVAL_SECONDS` | `900` | SQLiteの完全性検査間隔。300秒未満は既定値に戻す |
| `USER_DATA_DB` | `data/user_data.sqlite3` | SQLite DB のパス |
| `SUPABASE_URL` | 空欄 | Supabase Project URL（HTTPS） |
| `SUPABASE_SERVICE_ROLE_KEY` | 空欄 | サーバー専用 service role key |

`DEVELOPER_ID` は互換性のため管理者DMの宛先にも含めます。通知先はチャンネルか管理者IDの少なくとも一方を設定してください。DMを受け取る管理者はBotからのDMを許可する必要があります。

## 外部死活監視の有効化

Botプロセス自体が停止すると、Bot内部の監視タスクも停止するためDiscordへ障害通知を送れません。その穴を補うため、GitHub Actions が5分ごとにSupabase上のheartbeatを確認します。

### 1. Supabase migrationを適用

次のmigrationを順番に適用してください。

- `20261110000000_create_ops_heartbeat.sql`
- `20261203000000_add_discord_bot_heartbeat.sql`

2つ目のmigrationで `ops_heartbeat` に `discord-bot` / `bot_runtime` の行を保存できるようになります。既存のRLSとservice_role限定権限は維持します。

### 2. Bot側の環境変数を設定

Botの `.env` に `SUPABASE_URL` と `SUPABASE_SERVICE_ROLE_KEY` を設定します。Botは内部ヘルスチェックのたびに `discord-bot` heartbeatを更新します。

service role key はサーバー側だけで使用してください。Discordメッセージ、ログ、Issue、ソースコードへ出力しないでください。

### 3. GitHub Actions Secretsを設定

Repository Settings → Secrets and variables → Actions → Repository secrets に以下を登録します。

| Secret | 値 |
| --- | --- |
| `SUPABASE_URL` | Supabase Project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service_role key |
| `DISCORD_HEALTH_WEBHOOK_URL` | 任意。外部監視の障害・復旧通知を送るDiscord Webhook URL |

Workflow `.github/workflows/uptime-monitor.yml` は5分ごとにheartbeatを確認し、最終更新から600秒を超えた場合に障害Issueを1件作成します。復旧を確認すると同じIssueに復旧コメントを追加して自動クローズします。`DISCORD_HEALTH_WEBHOOK_URL` を設定した場合は、障害の初回検知と復旧時にDiscordにも通知します。未設定でもGitHub Issueによる記録は動作します。Issue作成にはWorkflowの `issues: write` 権限を使用します。

初回は Actions タブから **External Bot Uptime Monitor** を手動実行して動作を確認できます。手動実行の前にSupabase migrationと両方のSecretを設定してください。

## 管理者コマンド

`/health` は `HEALTH_ADMIN_USER_IDS` または `DEVELOPER_ID` に登録されたユーザーのみ実行できます。結果は実行者にだけ表示されます。

## 通知例

- `🚨 SQLite health check failed`: 連続失敗がしきい値に達したとき
- `✅ SQLite recovered`: 正常状態へ復帰したとき
- `[monitor] gakuseiBOT runtime heartbeat`: 外部監視がheartbeatの途絶を検出したとき

通知にはコンポーネント名、連続失敗回数、簡潔な理由のみを含めます。SQL本文、HTTPレスポンス本文、トークン、接続文字列は通知しません。

## 制約と注意

- 外部監視はGitHub Actionsのスケジュール実行に依存します。実行時刻は厳密な5分間隔を保証しません。
- heartbeatの最終更新から600秒を超えてから障害Issueを作成するため、停止直後の即時検知ではありません。
- GitHub Actions自体の障害、Supabase障害、Secretの誤設定でもheartbeatを取得できず、障害Issueが作成される場合があります。Issue本文の状態とActions実行ログを併せて確認してください。
- Supabase migrationを適用していない場合、Botからのheartbeat更新は失敗します。
- Supabase Freeプランの自動一時停止を防ぐ保証ではありません。
- Discord Gatewayだけが切断されている場合、Botプロセスはheartbeatを更新し続ける可能性があります。Gatewayの状態は内部監視のDiscord通知と `/health` で確認してください。
