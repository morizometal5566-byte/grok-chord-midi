# grok-chord-midi

Roman-numeral chord progressions → MIDI with smooth voice leading; optional Grok mode turns a mood description into a progression.

- [日本語](#日本語) / [English](#english)

## 日本語

### 概要
ローマ数字のコード進行（`I V vi IV`, `ii7 V7 Imaj7` など）を、ボイスリーディング済みの MIDI（コード＋ベース）に書き出します。`--mood` で「雨の夜のシティポップ」のような雰囲気を書くと、Grok が進行を提案します（キー無しでも内蔵プリセットで動作）。

### インストール
```bash
git clone https://github.com/morizometal5566-byte/grok-chord-midi.git
cd grok-chord-midi
python --version   # 3.9+ ; no third-party packages needed
```

### 使い方
```bash
python chordmidi.py --key C --prog "I V vi IV" -o pop.mid
python chordmidi.py --key A --mode minor --prog "i bVI bIII bVII" --beats 2 -o epic.mid
python chordmidi.py --mood "rainy night city pop" -o mood.mid     # Grok (falls back offline)
```
Drag the `.mid` into Studio One / any DAW. Chord names are stored as MIDI markers. Supported suffixes: `7 maj7 sus2 sus4 add9 dim ° ø aug`, borrowed chords with `b`/`#` (e.g. `bVII`).

### Grok 連携（任意）
xAI の Grok API（OpenAI 互換エンドポイント `https://api.x.ai/v1`）を使う機能があります。
- API キーは環境変数 `XAI_API_KEY` **からのみ**読み込みます（ファイル保存・ログ出力なし）。
- モデルは既定で `grok-4.7`。`--model` か環境変数 `XAI_MODEL` で変更できます。
- キーが無い・通信できない場合は、内蔵のオフライン機能に自動で切り替わります。

### 出力例
```text
key A minor | i bVI bIII bVII
chords: Am - F - C - G
wrote x.mid (410 bytes)
key C major | IVmaj7 iii7 vi7 V7
chords: Fmaj7 - Em7 - Am7 - G7
built-in preset 'chill' (set XAI_API_KEY for Grok suggestions)
wrote y.mid (490 bytes)
```

### テスト
```bash
python -m unittest discover -s tests
```

### メモ
- このリポジトリは AI アシスタントの支援を受けて作成し、テストを実行して動作を確認しています。
- ローカル専用ツールです。サーバー機能・待ち受けポートはありません。詳しくは [SECURITY.md](SECURITY.md)。

## English

### What it is
Turns roman-numeral progressions into a MIDI file (chords with smooth voice leading + bass track). With `--mood`, describe a feeling and Grok suggests a key, progression and tempo; without an API key a built-in mood table is used.

### Install
```bash
git clone https://github.com/morizometal5566-byte/grok-chord-midi.git
cd grok-chord-midi
python --version   # 3.9+ ; no third-party packages needed
```

### Usage
```bash
python chordmidi.py --key C --prog "I V vi IV" -o pop.mid
python chordmidi.py --key A --mode minor --prog "i bVI bIII bVII" --beats 2 -o epic.mid
python chordmidi.py --mood "rainy night city pop" -o mood.mid     # Grok (falls back offline)
```
Drag the `.mid` into Studio One / any DAW. Chord names are stored as MIDI markers. Supported suffixes: `7 maj7 sus2 sus4 add9 dim ° ø aug`, borrowed chords with `b`/`#` (e.g. `bVII`).

### Grok integration (optional)
Some features call the xAI Grok API (OpenAI-compatible endpoint `https://api.x.ai/v1`).
- The key is read **only** from the `XAI_API_KEY` environment variable (never stored or logged).
- Default model: `grok-4.7`; override with `--model` or `XAI_MODEL`.
- Without a key (or if the API is unreachable) the tool falls back to its built-in offline mode.

```bash
export XAI_API_KEY="your-key"          # macOS / Linux
$env:XAI_API_KEY = "your-key"          # Windows PowerShell
```

### Example output
```text
key A minor | i bVI bIII bVII
chords: Am - F - C - G
wrote x.mid (410 bytes)
key C major | IVmaj7 iii7 vi7 V7
chords: Fmaj7 - Em7 - Am7 - G7
built-in preset 'chill' (set XAI_API_KEY for Grok suggestions)
wrote y.mid (490 bytes)
```

### Tests
```bash
python -m unittest discover -s tests
```

### Notes
- This project was built with AI assistance; the code is covered by tests that are run before each release.
- Local-only tool: no server, no listening ports. See [SECURITY.md](SECURITY.md).

## License
MIT - see [LICENSE](LICENSE).
