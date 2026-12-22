# 環境変数リファレンス（自動生成）

> .env.example と Python ソースコードから生成されます。秘密情報の値は出力しません。

| 変数 | サンプル既定値 | 説明 |
| --- | --- | --- |
| **DEVELOPER_ID** | 未設定 | 説明は未記載です。 |
| **DISCORD_TOKEN** | 非公開 | 説明は未記載です。 |
| **ENV_FILE** | コード側で確認 | .env.example に説明を追加してください。 |
| **FEEDBACK_CHANNEL_ID** | 未設定 | 説明は未記載です。 |
| **HEALTH_ADMIN_USER_IDS** | 未設定 | 説明は未記載です。 |
| **HEALTH_ALERT_CHANNEL_ID** | 未設定 | Health monitoring and administrator alerts. Configure a Discord text channel and/or comma-separated admin user IDs. |
| **HEALTH_CHECK_INTERVAL_SECONDS** | 60 | 説明は未記載です。 |
| **HEALTH_FAILURE_THRESHOLD** | 2 | 説明は未記載です。 |
| **HEALTH_SQLITE_FULL_CHECK_INTERVAL_SECONDS** | 900 | Run the full SQLite integrity scan at this interval (minimum 300 seconds). |
| **HEAVY_COGS_PATH** | data/heavy_cogs.json | 説明は未記載です。 |
| **HEAVY_THRESHOLD** | 1.5 | 説明は未記載です。 |
| **HSS_API_TOKEN** | 未設定 | 説明は未記載です。 |
| **HSS_CLASS** | 未設定 | 説明は未記載です。 |
| **HSS_GRADE** | 未設定 | 説明は未記載です。 |
| **HSS_SCHOOL_ID** | 未設定 | 説明は未記載です。 |
| **INSTALL_HSS** | false | Optional HSS timetable integration. The project runtime is standardized on Python 3.12. Set true to install HSS.py into the Docker image. |
| **LOG_BACKUP_COUNT** | 5 | 説明は未記載です。 |
| **LOG_FILE** | logs/gakuseibot.log | 説明は未記載です。 |
| **LOG_LEVEL** | INFO | Central application logging. Logs are written to stdout/stderr and to a rotating UTF-8 file. |
| **LOG_MAX_BYTES** | 5242880 | 説明は未記載です。 |
| **PREFIX** | / | 説明は未記載です。 |
| **REPORT_CHANNEL_ID** | 未設定 | 説明は未記載です。 |
| **SUPABASE_SERVICE_ROLE_KEY** | 未設定 | 説明は未記載です。 |
| **SUPABASE_URL** | 未設定 | Supabase is used for application heartbeat reporting (server-side key only). Apply the ops_heartbeat migrations before enabling the external uptime monitor. |
| **USER_DATA_DB** | コード側で確認 | .env.example に説明を追加してください。 |
