# Security Policy

## Scope / 設計方針

- This project is a local tool (CLI / local script / static page). It runs **no server**, opens **no ports** and has **no authentication system**.
- このプロジェクトはローカル専用ツールです。サーバー機能・待ち受けポート・認証機能はありません。
- If it talks to the xAI Grok API, the key is read **only** from the `XAI_API_KEY` environment variable. It is never written to disk, logged or committed.
- xAI Grok API を使う場合、キーは環境変数 `XAI_API_KEY` からのみ読み込み、保存・ログ出力はしません。
- Only derived text/metadata you pass in is sent to the API (never audio files or folder listings unless stated in the README).

## Supported versions

Only the latest commit on `main` is supported.

## Reporting a vulnerability / 脆弱性の報告

Please use GitHub's **private vulnerability reporting** ("Security" tab → "Report a vulnerability").
Please do not open a public issue for security problems.

脆弱性は GitHub の「Security」タブ → "Report a vulnerability" から非公開で報告してください。公開 Issue には書かないでください。
