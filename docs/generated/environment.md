# 環境変数リファレンス（自動生成）

> .env.example と Python ソースコードから生成されます。秘密情報の値は出力しません。

| 変数 | サンプル既定値 | 説明 |
| --- | --- | --- |
| **DEVELOPER_ID** | 未設定 | Discord user ID allowed to use developer-only operations. |
| **DISCORD_TOKEN** | 非公開 | Required Discord bot token. Keep this value secret. |
| **ENV_FILE** | .env | Optional path to the environment file loaded at startup. Defaults to .env. |
| **FEEDBACK_CHANNEL_ID** | 未設定 | Discord text channel ID that receives /feedback submissions. |
| **HEALTH_ADMIN_USER_IDS** | 未設定 | Comma-separated Discord user IDs that receive health alerts by DM. |
| **HEALTH_ALERT_CHANNEL_ID** | 未設定 | Discord health monitoring and administrator alerts. Discord text channel for failure/recovery notifications. |
| **HEALTH_CHECK_INTERVAL_SECONDS** | 60 | Internal health-check interval in seconds. Values below 30 use the default. |
| **HEALTH_FAILURE_THRESHOLD** | 2 | Number of consecutive failures required before an alert is sent. |
| **HEALTH_SQLITE_FULL_CHECK_INTERVAL_SECONDS** | 900 | Full SQLite integrity scan interval in seconds. Minimum is 300 seconds. |
| **HEAVY_COGS_PATH** | data/heavy_cogs.json | JSON file used to store Cog loading/skip metadata. |
| **HEAVY_THRESHOLD** | 1.5 | Cog load-time warning threshold in seconds. Must be a positive number. |
| **HSS_API_TOKEN** | 未設定 | HSS API application token. Required only when timetable integration is enabled; keep secret. |
| **HSS_CLASS** | 未設定 | Positive integer identifying the target class in HSS. |
| **HSS_GRADE** | 未設定 | Positive integer identifying the target grade in HSS. |
| **HSS_SCHOOL_ID** | 未設定 | Positive integer identifying the school in HSS. |
| **INSTALL_HSS** | false | Optional HSS timetable integration. Set true to install HSS.py into the Docker image; local installs use requirements-hss.txt. |
| **LOG_BACKUP_COUNT** | 5 | Number of rotated log files to retain. Set 0 to disable backups. |
| **LOG_FILE** | logs/gakuseibot.log | Rotating UTF-8 log file path. Set empty to disable file logging. |
| **LOG_LEVEL** | INFO | Central application logging. Log severity: DEBUG, INFO, WARNING, ERROR, or CRITICAL. |
| **LOG_MAX_BYTES** | 5242880 | Maximum size of one log file in bytes. Must be a positive integer. |
| **PREFIX** | / | Prefix used by prefix commands. Slash commands are unaffected. |
| **REPORT_CHANNEL_ID** | 未設定 | Discord text channel ID used for startup reports. |
| **SUPABASE_SERVICE_ROLE_KEY** | 未設定 | 説明は未記載です。 |
| **SUPABASE_URL** | 未設定 | Supabase is used for application heartbeat reporting (server-side key only). Apply the ops_heartbeat migrations before enabling the external uptime monitor. |
| **USER_DATA_DB** | data/user_data.sqlite3 | SQLite database path for personal notes, bookmarks, and reminders. In Docker Compose, /app/data is backed by the persistent bot-data volume. |
