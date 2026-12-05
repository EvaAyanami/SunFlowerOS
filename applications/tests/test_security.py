"""Centre de sécurité : analyse de systemctl --failed, ss -tulpn, getent, lsblk, last."""
import sys
import unittest

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "security-center"))
import security_bridge as sb  # noqa: E402

FAILED = """● bluetooth.service loaded failed failed Bluetooth service
snapper-cleanup.service loaded failed failed Daily Cleanup of Snapper Snapshots
"""

SS = """udp   UNCONN 0      0         127.0.0.53%lo:53         0.0.0.0:*
udp   UNCONN 0      0               0.0.0.0:5353       0.0.0.0:*    users:(("avahi-daemon",pid=612,fd=12))
tcp   LISTEN 0      4096          127.0.0.1:631        0.0.0.0:*    users:(("cupsd",pid=801,fd=7))
tcp   LISTEN 0      128             0.0.0.0:22         0.0.0.0:*
tcp   LISTEN 0      511                   *:8080             *:*    users:(("node",pid=4242,fd=21))
tcp   LISTEN 0      4096              [::1]:631           [::]:*
"""

LSBLK = """nvme0n1 disk
nvme0n1p1 part
nvme0n1p2 part
luks-3f2a9c1e-7b2d-4c55-9a1e-0f6b2d8c4e11 crypt
zram0 disk
"""

LAST = """lei      tty2         tty2             Wed Dec  3 08:12   still logged in
reboot   system boot  6.17.9-2-cachyos Wed Dec  3 08:11   still running
lei      tty2         tty2             Tue Dec  2 19:03 - down   (03:51)

wtmp begins Mon Nov  3 10:00:02 2026
"""


class SecurityParsing(unittest.TestCase):
    def test_failed_units(self):
        self.assertEqual(sb.parse_failed_units(FAILED), ["bluetooth.service", "snapper-cleanup.service"])
        self.assertEqual(sb.parse_failed_units(""), [])

    def test_ss_exposed_first(self):
        ports = sb.parse_ss(SS)
        self.assertEqual(len(ports), 6)
        exposed = [p for p in ports if not p["loopback"]]
        self.assertEqual(sorted(p["port"] for p in exposed), ["22", "5353", "8080"])
        self.assertFalse(ports[0]["loopback"])                       # exposés en tête
        node = next(p for p in ports if p["port"] == "8080")
        self.assertEqual((node["proto"], node["process"]), ("tcp", "node"))
        self.assertTrue(next(p for p in ports if p["local"] == "127.0.0.53%lo:53")["loopback"])
        self.assertTrue(next(p for p in ports if p["local"] == "[::1]:631")["loopback"])

    def test_group_lsblk_last(self):
        self.assertEqual(sb.parse_group_members("wheel:x:998:lei,alice\n"), ["lei", "alice"])
        self.assertEqual(sb.parse_group_members("wheel:x:998:\n"), [])
        self.assertEqual(sb.parse_lsblk_crypt(LSBLK), ["luks-3f2a9c1e-7b2d-4c55-9a1e-0f6b2d8c4e11"])
        last = sb.parse_last(LAST)
        self.assertEqual(len(last), 3)
        self.assertTrue(last[0].startswith("lei"))


if __name__ == "__main__":
    unittest.main()
