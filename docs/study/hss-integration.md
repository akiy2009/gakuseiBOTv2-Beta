# HSS 時間割連携

## 概要

gakuseiBOT v2 は、HSS-Project が公開する [HSS.py](https://github.com/HSS-Project/HSS.py) を利用して、設定した学校・学年・クラスの時間割を Discord の `/timetable` コマンドで表示します。曜日を省略すると日本時間の今日を自動選択し、必要に応じて曜日を指定できます。

HSS.py 本体をこのリポジトリへコピーせず、upstream パッケージを依存関係として利用します。Discord 側の連携処理は `cogs/normal/timetable.py` に分離しているため、HSS を利用しない環境では追加パッケージも API 接続も不要です。

## 対応バージョンと依存関係

- Bot 実行環境: Python 3.12.x
- HSS.py API: upstream 2.0.0
- 依存定義: `requirements-hss.txt`
- upstream の固定 commit: `22c140be20856210dff2f35ea7813fd05aa1380a`

PyPI の公開ページでは 1.2.1 が最新リリースとして表示されますが、この連携コードは upstream GitHub の 2.0.0 API（`hss.Client`）を使用します。そのため、PyPI の古い 1.x 系を誤って導入しないよう、GitHub の特定 commit を指定しています。依存先の更新時は upstream の API 差分を確認し、テストと CI を通してから commit hash を更新してください。

## インストール

### ローカル環境

Python 3.12 の仮想環境を有効にし、リポジトリのルートで実行します。

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-hss.txt
python -m pip check
```

### Docker Compose

`.env` に次の設定を追加します。

```text
INSTALL_HSS=true
```

その後、イメージを再ビルドします。

```bash
docker compose build --no-cache bot
docker compose up -d
docker compose logs -f bot
```

`INSTALL_HSS` は Docker イメージのビルド引数です。値を変更しただけでは既存イメージ内の Python パッケージは変わらないため、必ず再ビルドしてください。

## HSS API の設定

HSS API application で発行した token と、参照する学校・クラスの ID を設定します。

```text
HSS_API_TOKEN=your_hss_application_token
HSS_SCHOOL_ID=123
HSS_GRADE=2
HSS_CLASS=3
```

| 変数 | 必須 | 形式 | 説明 |
| --- | --- | --- | --- |
| `HSS_API_TOKEN` | HSS 利用時必須 | 文字列 | HSS API application token |
| `HSS_SCHOOL_ID` | HSS 利用時必須 | 正の整数 | 表示対象の学校 ID |
| `HSS_GRADE` | HSS 利用時必須 | 正の整数 | 表示対象の学年 |
| `HSS_CLASS` | HSS 利用時必須 | 正の整数 | 表示対象のクラス番号 |
| `INSTALL_HSS` | Docker のみ | `true` / `false` | HSS.py をイメージへ追加するか |

上記 ID は設定例であり、実在する学校やクラスを示すものではありません。HSS アカウントがアクセスできる正しい ID を設定してください。token は `.env` やデプロイ環境の Secret に保存し、GitHub・Discord・ログへ貼り付けないでください。

## コマンドの使い方

1. Bot を起動または再起動します。
2. Discord で `/timetable` を選択します。
3. 曜日を選択します。
4. 指定した学校・学年・クラスの時間割が本人だけに表示されます（ephemeral response）。

表示対象は環境変数で指定した 1 クラスです。利用者ごとの学校選択・HSS アカウント認証・時間割編集は実装対象外です。

## 実装の流れ

```text
Bot startup
  └─ HssTimetableCog.cog_load()
       ├─ HSS 設定が不足 → not_configured（API 接続なし）
       ├─ 数値設定を検証
       ├─ hss.Client() を生成
       ├─ await client.setup(token=...)
       │    └─ token が参照できる学校データをキャッシュ
       ├─ client.get_school(HSS_SCHOOL_ID)
       ├─ school.classes[HSS_GRADE][HSS_CLASS]
       └─ state = ready

/timetable [day]
  ├─ day 省略 → Asia/Tokyo の現在曜日を選択
  ├─ day 指定 → 選択した曜日を使用
  └─ classroom.timeline.{sun,mon,tue,wed,thu,fri,sat}.lessons
       └─ Discord Embed（ephemeral）

Cog unload / 初期化失敗
  └─ await client.close()
```

HSS.py 2.x の公開 API に合わせ、`Client.setup()`、`Client.get_school()`、`School.classes`、`Class.timeline` を利用します。HSS の `setup()` は token がアクセスできる学校データを取得してメモリにキャッシュするため、Cog のロード時に一度だけ実行し、コマンド実行ごとに再接続しません。

## 障害時の動作

HSS の初期化失敗で Discord Bot 全体が停止しないようにしています。

| 状態 | 主な原因 | 対応 |
| --- | --- | --- |
| `not_configured` | 4 つの設定値のいずれかが空 | `.env` / Secret を確認 |
| `unsupported_python` | Python 3.12 未満 | Python 3.12.x で起動 |
| `invalid_configuration` | 学校・学年・クラス ID が整数でない、または 0 以下 | 正の整数へ修正 |
| `missing_dependency` | HSS.py が未インストール | `requirements-hss.txt` を導入、Docker は再ビルド |
| `school_not_found` | token の権限外、学校 ID の誤り | token の権限と学校 ID を確認 |
| `class_not_found` | 学年・クラスが存在しない | HSS 上の学年・クラス番号を確認 |
| `connection_failed` | API 接続・認証・応答形式の問題 | token の有効性と HSS API の稼働状況を確認 |

失敗時は利用者に原因の概要だけを表示し、token や API の生レスポンスを表示しません。ログには例外クラス名を記録し、秘密情報が例外メッセージに含まれる可能性を避けています。学校・クラスが見つからない場合や初期化途中で失敗した場合も、HTTP session を閉じます。

## テスト

HSS の実 token を使わず、モック Client で次のケースを確認します。

- HSS 未設定時に API 接続を試みない
- 学校・学年・クラス ID の入力検証
- 授業がない曜日、空データ、長い時間割の整形
- Markdown のエスケープ
- Client の正常初期化と終了処理
- 学校・クラスが見つからない場合の Client cleanup

```bash
python -m pytest -q tests/test_hss_timetable.py
```

実 API の token 権限・学校 ID・実データの内容はモックテストでは保証できません。導入先の HSS アカウントを使い、運用開始前に `/timetable` の実機確認を行ってください。

## upstream・ライセンス

- ソースコード: [HSS-Project/HSS.py](https://github.com/HSS-Project/HSS.py)
- 固定 commit: [22c140be20856210dff2f35ea7813fd05aa1380a](https://github.com/HSS-Project/HSS.py/commit/22c140be20856210dff2f35ea7813fd05aa1380a)
- PyPI: [HSS.py](https://pypi.org/project/HSS.py/)

upstream の `setup.py` には `license='MIT'` と MIT classifier が記載されています。PyPI の公開情報にも MIT License のメタデータがあります。ただし、ライセンス本文の配布・適用範囲は upstream の最新配布物と権利者の案内を確認してください。このリポジトリでは HSS.py のソースコードを複製せず、依存パッケージとして導入します。
