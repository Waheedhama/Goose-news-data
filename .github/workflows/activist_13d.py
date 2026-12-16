name: Fast Smart Money
on:
  schedule:
    - cron: "*/15 * * * *"
  workflow_dispatch:
permissions:
  contents: write
concurrency:
  group: smart-money
  cancel-in-progress: false
jobs:
  collect:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - run: python3 -c "import os, smart_money as s; s.UA = os.environ['SEC_UA']; s.main()"
        env:
          SEC_UA: ${{ secrets.SEC_UA }}
      - run: python3 activist_13d.py
        env:
          SEC_UA: ${{ secrets.SEC_UA }}
      - run: |
          git config user.name "news-bot"
          git config user.email "news-bot@users.noreply.github.com"
          touch activist_13d.csv
          git add smart_money.csv smart_money_seen.txt activist_13d.csv
          git diff --cached --quiet || git commit -m "fast smart money"
          git pull --rebase
          git push
