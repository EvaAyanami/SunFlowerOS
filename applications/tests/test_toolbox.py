"""Boîte à outils : fonctions pures."""
import hashlib
import string
import unittest

from tests import _helpers as H

import toolbox_logic as tl


class Toolbox(unittest.TestCase):
    def test_bases(self):
        self.assertEqual(tl.convert_base("255", 10), {"bin": "11111111", "oct": "377", "dec": "255", "hex": "FF"})
        self.assertEqual(tl.convert_base("0xff", 16)["dec"], "255")
        self.assertEqual(tl.convert_base("-1010", 2)["dec"], "-10")
        self.assertEqual(tl.convert_base("1" * 100, 2)["dec"], str(2**100 - 1))
        with self.assertRaises(ValueError):
            tl.convert_base("12", 2)

    def test_encodings(self):
        self.assertEqual(tl.b64_encode("Bonjour 🌻"), "Qm9uam91ciDwn4y7")
        self.assertEqual(tl.b64_decode("Qm9uam91ciDwn4y7"), "Bonjour 🌻")
        self.assertEqual(tl.b64_decode(tl.b64_encode("??>>", True), True), "??>>")
        self.assertEqual(tl.hex_encode("AB"), "41 42")
        self.assertEqual(tl.hex_decode("0x4142"), "AB")
        with self.assertRaises(ValueError):
            tl.b64_decode("@@@")

    def test_hash(self):
        self.assertEqual(tl.hash_text("abc", "sha256"), hashlib.sha256(b"abc").hexdigest())
        f = H.tmpdir() / "f.bin"
        f.write_bytes(b"x" * 3_000_000)
        self.assertEqual(tl.hash_file(f, "sha512", chunk=4096), hashlib.sha512(b"x" * 3_000_000).hexdigest())
        d = tl.hash_text("abc", "md5")
        self.assertTrue(tl.verify_digest(" " + d.upper() + "\n", d))
        self.assertFalse(tl.verify_digest("", d))
        with self.assertRaises(ValueError):
            tl.hash_text("a", "crc32")

    def test_password(self):
        for _ in range(50):
            p = tl.generate_password(12, symbols=False, avoid_ambiguous=True)
            self.assertEqual(len(p), 12)
            self.assertTrue(any(c in string.ascii_lowercase for c in p))
            self.assertTrue(any(c in string.ascii_uppercase for c in p))
            self.assertTrue(any(c in string.digits for c in p))
            self.assertFalse(set(p) & tl.AMBIGUOUS)
        with self.assertRaises(ValueError):
            tl.generate_password(10, False, False, False, False)
        self.assertAlmostEqual(tl.entropy_bits(10, 64), 60.0)

    def test_json(self):
        self.assertEqual(tl.json_format('{"b":1,"a":[1,2]}', 0, True), '{"a":[1,2],"b":1}')
        self.assertIn('\n  "a"', tl.json_format('{"a":1}', 2))
        ok, msg, line, col = tl.json_check('{\n "a": }')
        self.assertFalse(ok)
        self.assertEqual(line, 2)

    def test_units(self):
        self.assertAlmostEqual(tl.convert_unit(1, "length", "mi", "km"), 1.609344)
        self.assertAlmostEqual(tl.convert_unit(100, "temperature", "°C", "°F"), 212)
        self.assertAlmostEqual(tl.convert_unit(0, "temperature", "K", "°C"), -273.15)
        self.assertAlmostEqual(tl.convert_unit(1, "data", "Gio", "Mo"), 1073.741824)
        with self.assertRaises(ValueError):
            tl.convert_unit(-1, "temperature", "K", "°C")
        self.assertEqual(tl.fmt_number(0.1), "0.1")

    def test_diff(self):
        lines, ratio = tl.text_diff("a\nb\n", "a\nc\n")
        kinds = [l["kind"] for l in lines]
        self.assertIn("add", kinds)
        self.assertIn("del", kinds)
        self.assertTrue(0 < ratio < 1)
        self.assertEqual(tl.text_diff("x", "x")[0], [])

    def test_qr_optional(self):
        if tl.qr_available():
            self.assertTrue(tl.qr_svg_data_url("x").startswith("data:image/svg+xml;base64,"))
        else:
            self.assertFalse(tl.qr_available())

    def test_bridge_wrappers(self):
        H.qapp()
        import toolbox_bridge
        b = toolbox_bridge.ToolboxBridge()
        self.assertFalse(b.convertBase("zz", 10)["ok"])
        self.assertEqual(b.encode("b64-dec", "//8=", False)["ok"], False)      # octets non UTF-8
        self.assertEqual(b.hashText("x", ""), "")
        r = b.password(16, True, True, True, True, False)
        self.assertTrue(r["ok"])
        self.assertGreater(r["bits"], 90)
        self.assertEqual(b.convertUnit("1,5", "length", "km", "m")["result"], "1 500")
        self.assertFalse(b.jsonFormat("{", 2, False)["ok"])


if __name__ == "__main__":
    unittest.main()
