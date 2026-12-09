"""R21-C01 targeted presentation model and exclusive profile publication."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from wave_display_profile import DisplayProfile, load_profile, normalize_name, parse_profile, save_profile


class DisplayProfileTests(unittest.TestCase):
    def test_identity_and_immutable_rename(self):
        default = DisplayProfile()
        changed = default.renamed(0, '  O\u0308lc\u0327u\u0308m  ').renamed(7, 'SDA-8')
        self.assertEqual(changed.identity(0), 'CH1 (Ölçüm)')
        self.assertEqual(changed.identity(7), 'CH8 (SDA-8)')
        self.assertEqual(default.identity(0), 'CH1')
        self.assertEqual(changed.visible, default.visible)
        self.assertEqual(changed.renamed(7, '').identity(7), 'CH8')
        for bit in (-1, 8, True, '1'):
            with self.assertRaises(ValueError): changed.identity(bit)

    def test_bounded_unicode(self):
        for value in ('İğüşöç', 'CLK (24V)', 'A'*24, ''):
            self.assertEqual(normalize_name(value), value)
        for value in ('A'*25, 'A\nB', 'A\tB', 'A\u202eB', 'A\u200bB', 'A\u00a0B', 'А', '😃', '---', '\ud800', 42):
            with self.subTest(value=repr(value)), self.assertRaises(ValueError): normalize_name(value)

    def test_exact_schema_and_roundtrip(self):
        profile = DisplayProfile(('CLK', '', 'Ölçüm', '', '', '', '', 'SDA'), (True, False, True, False, False, False, False, True))
        self.assertEqual(parse_profile(profile.to_bytes()), profile)
        self.assertEqual(parse_profile(profile.to_bytes()).to_bytes(), profile.to_bytes())
        obj = json.loads(profile.to_bytes())
        def invalid(mutator):
            candidate = json.loads(profile.to_bytes()); mutator(candidate)
            with self.assertRaises(ValueError): parse_profile(json.dumps(candidate).encode())
        for mutate in (lambda o:o.update(version=True), lambda o:o.update(version=2), lambda o:o.update(sha256='fake'), lambda o:o['channels'].reverse(), lambda o:o['channels'][1].update(ch=1), lambda o:o['channels'][0].update(ch=True), lambda o:o['channels'][0].update(visible=1), lambda o:o['channels'][0].update(name=' CLK'), lambda o:o['channels'][0].update(threshold=5), lambda o:o['channels'].pop(), lambda o:[r.update(visible=False) for r in o['channels']]):
            invalid(mutate)
        for raw in (b'{"kind":"x","kind":"y"}', b'\xff', b'[]', b' '*16385, b'{"version":NaN}', profile.to_bytes().replace(b'"ch": 1,', b'"ch": 1, "ch": 1,')):
            with self.assertRaises(ValueError): parse_profile(raw)
        self.assertEqual(obj['channels'][7]['ch'], 8)

    def test_no_overwrite_or_partial_publication(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'profile.json'; first = DisplayProfile().renamed(1,'DATA')
            save_profile(p, first); original = p.read_bytes()
            self.assertEqual(load_profile(p), first)
            with self.assertRaises(FileExistsError): save_profile(p, DisplayProfile())
            self.assertEqual(p.read_bytes(), original)
            q = Path(d)/'unsupported.json'
            with patch('wave_display_profile.os.link', side_effect=OSError('unsupported')):
                with self.assertRaises(OSError): save_profile(q, first)
            self.assertFalse(q.exists()); self.assertEqual(list(Path(d).iterdir()), [p])

    def test_competing_writers(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'profile.json'
            profiles = [DisplayProfile().renamed(0, f'Writer {i}') for i in range(8)]
            def writer(profile):
                try: save_profile(p, profile); return profile
                except FileExistsError: return None
            with ThreadPoolExecutor(max_workers=8) as executor:
                winners = [v for v in executor.map(writer, profiles) if v is not None]
            self.assertEqual(len(winners), 1); self.assertEqual(load_profile(p), winners[0])
            self.assertEqual(list(Path(d).iterdir()), [p])

if __name__ == '__main__': unittest.main()
