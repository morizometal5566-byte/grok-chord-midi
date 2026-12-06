import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chordmidi as cm  # noqa: E402
import grok_client  # noqa: E402
import midi  # noqa: E402


class ChordTest(unittest.TestCase):
    def test_roman(self):
        self.assertEqual(cm.chord_from_roman("I", 0, "major")[0], "C")
        self.assertEqual(cm.chord_from_roman("vi", 0, "major")[0], "Am")
        self.assertEqual(cm.chord_from_roman("V7", 0, "major")[0], "G7")
        self.assertEqual(cm.chord_from_roman("ii7", 0, "major")[0], "Dm7")
        self.assertEqual(cm.chord_from_roman("bVII", 0, "major")[0], "A#")
        self.assertEqual(cm.chord_from_roman("i", 9, "minor")[0], "Am")
        self.assertEqual(cm.chord_from_roman("vii°", 0, "major")[0], "Bdim")
        with self.assertRaises(ValueError):
            cm.chord_from_roman("X", 0, "major")

    def test_voice_leading_is_smooth(self):
        chords = [cm.chord_from_roman(t, 0, "major")[1] for t in "I V vi IV".split()]
        voiced = cm.voice_lead(chords)
        for a, b in zip(voiced, voiced[1:]):
            self.assertLess(abs(sum(a) / len(a) - sum(b) / len(b)), 7)

    def test_midi_bytes(self):
        self.assertEqual(midi.vlq(0x7F), b"\x7f")
        self.assertEqual(midi.vlq(0x80), b"\x81\x00")
        data = cm.build_midi([cm.chord_from_roman("I", 0, "major")], 120, 4, 1, True)
        self.assertTrue(data.startswith(b"MThd"))
        self.assertEqual(data.count(b"MTrk"), 3)

    def test_offline_mood(self):
        self.assertEqual(cm.offline_mood("切ない夜")[0], "major")
        self.assertEqual(cm.offline_mood("dark techno")[1], "i iv bVI V7")

    def test_grok_mood_parses_and_validates(self):
        reply = '```json\n{"key":"Eb","mode":"major","progression":["IVmaj7","V7","iii7","vi7"],"bpm":92,"explanation":"x"}\n```'
        with mock.patch.object(grok_client, "chat", return_value=reply):
            r = cm.grok_mood("city pop")
        self.assertEqual(r["progression"], "IVmaj7 V7 iii7 vi7")
        with mock.patch.object(grok_client, "chat", return_value='{"progression":["Q9"]}'):
            with self.assertRaises(ValueError):
                cm.grok_mood("x")

    def test_cli_without_key_falls_back(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"XAI_API_KEY": ""}):
            out = os.path.join(d, "m.mid")
            self.assertEqual(cm.main(["--mood", "chill", "-o", out]), 0)
            self.assertTrue(Path(out).read_bytes().startswith(b"MThd"))


if __name__ == "__main__":
    unittest.main()
