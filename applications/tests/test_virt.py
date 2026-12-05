"""Centre de virtualisation : virsh list --all, drapeaux CPU, commande virt-install."""
import sys
import unittest

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "virtualization-center"))
import virt_bridge as vb  # noqa: E402

VIRSH_LIST = """ Id   Name          State
------------------------------
 3    debian13      running
 -    win11         shut off
 -    arch test     shut off

"""

CPUINFO = """processor\t: 0
vendor_id\t: AuthenticAMD
model name\t: AMD Ryzen 7 7840U w/ Radeon 780M Graphics
flags\t\t: fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov svm extapic cr8_legacy abm
"""


class VirtLogic(unittest.TestCase):
    def test_virsh_list(self):
        vms = vb.parse_virsh_list(VIRSH_LIST)
        self.assertEqual([(v["id"], v["name"], v["state"], v["running"]) for v in vms],
                         [("3", "debian13", "running", True), ("-", "win11", "shut off", False),
                          ("-", "arch test", "shut off", False)])
        self.assertEqual(vb.parse_virsh_list(" Id   Name   State\n-----------\n\n"), [])

    def test_cpu_flag(self):
        self.assertEqual(vb.parse_cpu_flag(CPUINFO), "svm")
        self.assertEqual(vb.parse_cpu_flag(CPUINFO.replace(" svm", " vmx")), "vmx")
        self.assertEqual(vb.parse_cpu_flag(CPUINFO.replace(" svm", "")), "")

    def test_virt_install(self):
        a = vb.virt_install_argv("debian13", "/home/lei/debian-13.iso", 4096, 2, 40, True)
        self.assertEqual(a[:3], ["virt-install", "--connect", "qemu:///system"])
        self.assertEqual(a[-2:], ["--boot", "uefi"])
        self.assertIn("size=40", a)
        self.assertNotIn("--boot", vb.virt_install_argv("d", "/x.iso", 1024, 1, 8, False))
        for args in (("-x", "/a.iso", 1024, 1, 8), ("d", "rel.iso", 1024, 1, 8), ("d", "/a.img", 1024, 1, 8),
                     ("d", "/a.iso", 0, 1, 8)):
            with self.assertRaises(ValueError):
                vb.virt_install_argv(*args, False)


if __name__ == "__main__":
    unittest.main()
