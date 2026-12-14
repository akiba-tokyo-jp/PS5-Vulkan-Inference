#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline regression checks for selectable Mesa driver profiles and patch contracts."""

import importlib.util
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
DRIVER_MESA = ROOT / "driver/mesa"
if str(DRIVER_MESA) not in sys.path:
    sys.path.insert(0, str(DRIVER_MESA))

from build_members import ALLOWED_MESA_PREFIXES

SPEC = importlib.util.spec_from_file_location("build_profile", DRIVER_MESA / "build_profile.py")
BUILD_PROFILE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILD_PROFILE)

CLIENT_NATIVE_COMPATIBILITY_MEMBERS = {
    "radv_device.c.o",
    "radv_device_memory.c.o",
    "radv_physical_device.c.o",
}


class DriverProfileContractTests(unittest.TestCase):
    def test_existing_profiles_preserve_expected_members(self):
        self.assertEqual(
            BUILD_PROFILE.expected_changed_members("control"),
            ["winsys_ps5_radv_ps5_winsys.c.o"],
        )
        for profile in ("mixed-fma", "late-licm", "combined", "cumulative-idle"):
            with self.subTest(profile=profile):
                self.assertEqual(
                    BUILD_PROFILE.expected_changed_members(profile),
                    ["winsys_ps5_radv_ps5_winsys.c.o", "radv_shader.c.o"],
                )

    def test_cumulative_gl2_mid_split_profile_contract(self):
        self.assertIn("cumulative-gl2-mid-split", BUILD_PROFILE.PROFILES)
        patches, defines = BUILD_PROFILE.PROFILES["cumulative-gl2-mid-split"]
        self.assertEqual(
            patches,
            [
                "0001-ps5-validate-completion-snapshot.patch",
                "0001-ps5-skip-idle-marker-poll.patch",
                "0001-ps5-combine-half-select-late-licm.patch",
                "0001-ps5-retain-mid-split-gl2-and-light-eop.patch",
            ],
        )
        self.assertEqual(defines, BUILD_PROFILE.DEFINES)
        changed = BUILD_PROFILE.expected_changed_members("cumulative-gl2-mid-split")
        self.assertEqual(
            changed,
            [
                "winsys_ps5_radv_ps5_winsys.c.o",
                "radv_shader.c.o",
                "radv_queue.c.o",
                "winsys_ps5_radv_ps5_cs.c.o",
            ],
        )
        self.assertTrue(CLIENT_NATIVE_COMPATIBILITY_MEMBERS.isdisjoint(changed))

    def test_cumulative_compute_gl2_profile_contract(self):
        self.assertIn("cumulative-compute-gl2", BUILD_PROFILE.PROFILES)
        patches, defines = BUILD_PROFILE.PROFILES["cumulative-compute-gl2"]
        self.assertEqual(
            patches,
            [
                "0001-ps5-validate-completion-snapshot.patch",
                "0001-ps5-skip-idle-marker-poll.patch",
                "0001-ps5-combine-half-select-late-licm.patch",
                "0001-ps5-retain-mid-split-gl2-and-light-eop.patch",
                "0001-ps5-elide-non-gfx-compute-cb-db-and-gl2-barriers.patch",
            ],
        )
        self.assertEqual(defines, BUILD_PROFILE.DEFINES)
        changed = BUILD_PROFILE.expected_changed_members("cumulative-compute-gl2")
        self.assertEqual(
            changed,
            [
                "winsys_ps5_radv_ps5_winsys.c.o",
                "radv_shader.c.o",
                "radv_queue.c.o",
                "winsys_ps5_radv_ps5_cs.c.o",
                "meta_radv_meta_buffer.c.o",
                "radv_cmd_buffer.c.o",
            ],
        )
        self.assertTrue(CLIENT_NATIVE_COMPATIBILITY_MEMBERS.isdisjoint(changed))

    def test_cumulative_compute_gl2_cache_profile_contract(self):
        self.assertIn("cumulative-compute-gl2-cache", BUILD_PROFILE.PROFILES)
        self.assertEqual(
            BUILD_PROFILE.PROFILE_CACHE_ISOLATION_PROFILES,
            frozenset({"cumulative-compute-gl2-cache", "cumulative-compute-gl2-cache-fastwait"}),
        )
        patches, defines = BUILD_PROFILE.PROFILES["cumulative-compute-gl2-cache"]
        self.assertEqual(
            patches,
            [
                "0001-ps5-validate-completion-snapshot.patch",
                "0001-ps5-skip-idle-marker-poll.patch",
                "0001-ps5-combine-half-select-late-licm.patch",
                "0001-ps5-retain-mid-split-gl2-and-light-eop.patch",
                "0001-ps5-elide-non-gfx-compute-cb-db-and-gl2-barriers.patch",
                "0001-ps5-isolate-persistent-cache-by-profile-id.patch",
            ],
        )
        self.assertEqual(defines, BUILD_PROFILE.DEFINES)
        changed = BUILD_PROFILE.expected_changed_members("cumulative-compute-gl2-cache")
        self.assertEqual(
            changed,
            [
                "winsys_ps5_radv_ps5_winsys.c.o",
                "radv_shader.c.o",
                "radv_queue.c.o",
                "winsys_ps5_radv_ps5_cs.c.o",
                "meta_radv_meta_buffer.c.o",
                "radv_cmd_buffer.c.o",
                "disk_cache.c.o",
                "vk_pipeline_cache.c.o",
            ],
        )
        self.assertTrue(CLIENT_NATIVE_COMPATIBILITY_MEMBERS.isdisjoint(changed))

    def test_cumulative_compute_gl2_cache_fastwait_profile_contract(self):
        self.assertIn("cumulative-compute-gl2-cache-fastwait", BUILD_PROFILE.PROFILES)
        patches, defines = BUILD_PROFILE.PROFILES["cumulative-compute-gl2-cache-fastwait"]
        self.assertEqual(
            patches,
            [
                "0001-ps5-validate-completion-snapshot.patch",
                "0001-ps5-skip-idle-marker-poll.patch",
                "0001-ps5-pace-fence-wait-spin-and-micro-sleep.patch",
                "0001-ps5-combine-half-select-late-licm.patch",
                "0001-ps5-retain-mid-split-gl2-and-light-eop.patch",
                "0001-ps5-elide-non-gfx-compute-cb-db-and-gl2-barriers.patch",
                "0001-ps5-isolate-persistent-cache-by-profile-id.patch",
            ],
        )
        self.assertEqual(defines, BUILD_PROFILE.DEFINES)
        changed = BUILD_PROFILE.expected_changed_members("cumulative-compute-gl2-cache-fastwait")
        self.assertEqual(
            changed,
            [
                "winsys_ps5_radv_ps5_winsys.c.o",
                "radv_shader.c.o",
                "radv_queue.c.o",
                "winsys_ps5_radv_ps5_cs.c.o",
                "meta_radv_meta_buffer.c.o",
                "radv_cmd_buffer.c.o",
                "disk_cache.c.o",
                "vk_pipeline_cache.c.o",
            ],
        )
        self.assertTrue(CLIENT_NATIVE_COMPATIBILITY_MEMBERS.isdisjoint(changed))

    def test_capture_isa_appends_pipeline_member_only_when_requested(self):
        for profile in BUILD_PROFILE.PROFILES:
            with self.subTest(profile=profile):
                without_isa = BUILD_PROFILE.expected_changed_members(profile, capture_isa=False)
                with_isa = BUILD_PROFILE.expected_changed_members(profile, capture_isa=True)
                self.assertNotIn("radv_pipeline.c.o", without_isa)
                self.assertEqual(with_isa, without_isa + ["radv_pipeline.c.o"])

    def test_every_profile_patch_exists_and_declares_mit_header_and_safe_paths(self):
        seen_patches = set()
        for profile, (patches, defines) in BUILD_PROFILE.PROFILES.items():
            with self.subTest(profile=profile):
                self.assertTrue(patches)
                for define in defines:
                    self.assertRegex(define, r"^RADV_PS5_EXPERIMENT_[A-Z0-9_]+=1$")
                for name in patches:
                    seen_patches.add(name)
                    patch_path = DRIVER_MESA / "patches" / name
                    self.assertTrue(patch_path.is_file(), f"missing patch {name}")
        for name in sorted(seen_patches):
            with self.subTest(patch=name):
                text = (DRIVER_MESA / "patches" / name).read_text(encoding="utf-8")
                self.assertIn("From: PS5 Vulkan Inference downstream", text)
                self.assertIn("Subject:", text)
                self.assertIn("MIT", text)
                pairs = re.findall(r"^--- a/(\S+)\n\+\+\+ b/(\S+)\n", text, re.M)
                self.assertTrue(pairs, f"no diff headers in {name}")
                for left, right in pairs:
                    self.assertEqual(left, right)
                    rel = Path(left)
                    self.assertFalse(rel.is_absolute())
                    self.assertNotIn("..", rel.parts)
                    self.assertTrue(
                        left.startswith(ALLOWED_MESA_PREFIXES),
                        f"unexpected path {left} in {name}",
                    )
                    if name != "0001-ps5-isolate-persistent-cache-by-profile-id.patch":
                        self.assertTrue(left.startswith("src/amd/"))


if __name__ == "__main__":
    unittest.main()
