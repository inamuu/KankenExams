# Kanken Exams

漢検の PDF から問題画像と解答データを生成し、GitHub Pages に静的配信するサイトです。
現在は `2019 / 2020 / 2024` の `読み` と `書き取り` を収録しています。

## セットアップ

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python scripts/build.py
```

`scripts/build.py` は次を実施します。

- `pdf/` 内の対象 PDF を PNG に変換
- 問題画像を `dist/` に切り出し
- 問題画像と JSON データを `dist/` に生成
- 静的サイトを `dist/` に出力

## デプロイ

GitHub Actions で `dist/` を GitHub Pages にデプロイします。
