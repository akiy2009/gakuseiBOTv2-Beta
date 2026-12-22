# コマンドリファレンス（自動生成）

> このページは scripts/generate_docs.py により Cog のデコレーターと docstring から生成されます。手編集せず、ソースコード側を更新してください。

検出したコマンド定義: **48 件**

## **/about**

Botの説明を表示します

- 定義元: **cogs/normal/about.py**

## **/add**

メモを新しく保存します

- 定義元: **cogs/normal/information.py**
- 引数: **title** (str), **content** (str)

## **/add**

URLをブックマークに保存します

- 定義元: **cogs/normal/information.py**
- 引数: **url** (str), **title** (str | None) = **None**

## **/add**

指定した日時に自分へDMで通知します

- 定義元: **cogs/normal/reminders.py**
- 引数: **when** (str), **message** (str)

## **/admin**

開発者専用: Cogのロード状況を確認します

- 定義元: **cogs/admin/admin.py**

## **/announce**

全サーバーにお知らせを送信（開発者限定）

- 定義元: **cogs/admin/announce.py**

## **/avatar**

ユーザーのアバターを大きく表示します

- 定義元: **cogs/normal/utilities.py**
- 引数: **member** (discord.Member | None) = **None**

## **/botinfo**

Botの導入サーバー数とユーザー数を表示します

- 定義元: **cogs/normal/botinfo.py**

## **/calculate**

安全な四則演算式を計算します

- 定義元: **cogs/normal/utilities.py**
- 引数: **expression** (str)

## **/cancel**

登録したリマインダーを取り消します

- 定義元: **cogs/normal/reminders.py**
- 引数: **reminder_id** (app_commands.Range[int, 1])

## **/choose**

複数の候補からランダムに1つ選びます

- 定義元: **cogs/normal/utilities.py**
- 引数: **options** (str)

## **/coinflip**

コインを投げて表か裏かを決めます

- 定義元: **cogs/normal/utilities.py**

## **/delete**

保存したメモを削除します

- 定義元: **cogs/normal/information.py**
- 引数: **note_id** (app_commands.Range[int, 1])

## **/delete**

ブックマークを削除します

- 定義元: **cogs/normal/information.py**
- 引数: **bookmark_id** (app_commands.Range[int, 1])

## **/done**

リマインダーを完了として一覧から整理します

- 定義元: **cogs/normal/reminders.py**
- 引数: **reminder_id** (app_commands.Range[int, 1])

## **/embed**

埋め込みメッセージを作成します

- 定義元: **cogs/normal/embed.py**

## **/feedback**

運営にフィードバックを送信します

- 定義元: **cogs/normal/feedback.py**

## **/folder-create**

メモ用フォルダを作成します

- 定義元: **cogs/normal/archive_organization.py**
- 引数: **name** (str)

## **/folder-delete**

フォルダを削除します（メモ本体は残ります）

- 定義元: **cogs/normal/archive_organization.py**
- 引数: **folder_id** (app_commands.Range[int, 1])

## **/folders**

自分のフォルダ一覧を表示します

- 定義元: **cogs/normal/archive_organization.py**

## **/health**

管理者向けにBotとDBの状態を確認します

- 定義元: **cogs/normal/health.py**

## **/help**

コマンド一覧を表示します。選択メニューで使い方も確認できます

- 定義元: **cogs/normal/help.py**

## **/jsk**

🔧 Jishaku メインコマンド

- 定義元: **cogs/admin/jishaku.py**
- 引数: **action** (str)

## **/jsk-git**

🔄 Git情報を表示

- 定義元: **cogs/admin/jishaku.py**

## **/jsk-info**

📊 システム情報を表示

- 定義元: **cogs/admin/jishaku.py**

## **/jsk-load**

📦 拡張機能をロード

- 定義元: **cogs/admin/jishaku.py**
- 引数: **extension** (str)

## **/jsk-py**

🐍 Pythonコードを実行

- 定義元: **cogs/admin/jishaku.py**
- 引数: **code** (str)

## **/jsk-reload**

🔄 拡張機能をリロード

- 定義元: **cogs/admin/jishaku.py**
- 引数: **extension** (str)

## **/jsk-sh**

💻 シェルコマンドを実行

- 定義元: **cogs/admin/jishaku.py**
- 引数: **command** (str)

## **/jsk-unload**

📤 拡張機能をアンロード

- 定義元: **cogs/admin/jishaku.py**
- 引数: **extension** (str)

## **/list**

保存したブックマークを表示します

- 定義元: **cogs/normal/information.py**

## **/list**

自分の未完了リマインダーを表示します

- 定義元: **cogs/normal/reminders.py**

## **/organize**

メモにフォルダとタグを設定します

- 定義元: **cogs/normal/archive_organization.py**
- 引数: **note_id** (app_commands.Range[int, 1]), **folder** (str | None) = **None**, **tags** (str | None) = **None**

## **/ping**

サービスの応答速度を測定します。

- 定義元: **cogs/normal/ping.py**

## **/poll**

ボタンで投票できるアンケートを作成します

- 定義元: **cogs/normal/utilities.py**
- 引数: **question** (str), **options** (str)

## **/reload**

開発者専用: 指定したCogをリロードします

- 定義元: **cogs/admin/admin.py**
- 引数: **cog** (str)

## **/report**

不正行為や規約違反を運営へ報告します

- 定義元: **cogs/normal/report.py**

## **/rolepanel**

安全なセルフサービス用ロール選択パネルを作成します。

- 定義元: **cogs/normal/rolepanel.py**
- 引数: **description** (str) = **'以下のメニューからロールを選択してください。'**

## **/search**

フォルダ名またはタグ名でメモを検索します

- 定義元: **cogs/normal/archive_organization.py**
- 引数: **folder** (str | None) = **None**, **tag** (str | None) = **None**

## **/search**

タイトルやURLから検索します

- 定義元: **cogs/normal/information.py**
- 引数: **keyword** (str)

## **/serverinfo**

サーバーの基本情報を表示します

- 定義元: **cogs/normal/utilities.py**

## **/shorten**

URLを短縮します

- 定義元: **cogs/normal/shorten.py**
- 引数: **url** (str)

## **/snooze**

リマインダーを指定した分数だけ延期します

- 定義元: **cogs/normal/reminders.py**
- 引数: **reminder_id** (app_commands.Range[int, 1]), **minutes** (app_commands.Range[int, 1, 10080])

## **/timestamp**

日本時間の日時をDiscordタイムスタンプに変換します

- 定義元: **cogs/normal/timestanp.py**
- 引数: **date_str** (str), **type** (app_commands.Choice[str])

## **/timetable**

HSS に登録された曜日別の時間割を表示します

- 定義元: **cogs/normal/timetable.py**
- 引数: **day** (app_commands.Choice[str] | None) = **None**

## **/userinfo**

メンバーの基本情報を表示します

- 定義元: **cogs/normal/utilities.py**
- 引数: **member** (discord.Member | None) = **None**

## **/view**

指定したメモの内容を表示します

- 定義元: **cogs/normal/information.py**
- 引数: **note_id** (app_commands.Range[int, 1])

## **/wiki**

Wikipediaで調べ物をします

- 定義元: **cogs/normal/wiki.py**
- 引数: **query** (str)
