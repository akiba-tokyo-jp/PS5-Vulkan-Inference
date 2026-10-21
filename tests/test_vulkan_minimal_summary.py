"""Manual offline checks: incomplete/incorrect data must not become evidence."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('summary', Path(__file__).resolve().parents[1] /
                                             'benchmarks/vulkan_minimal/summarize.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SummaryChecks(unittest.TestCase):
    def setUp(self):
        lines = ['BEGIN build=synthetic']
        for case in range(3):
            for index in range(37):
                phase = 'warmup' if index < 6 else 'warm'
                lines.append(f'SAMPLE case={case} index={index} phase={phase} '
                             f'words={1048576 if case == 2 else 4096} '
                             f'dispatches={32 if case == 1 else 1} mismatches=0 '
                             'submit_ns=10 wait_ns=20 wall_ns=30 thread_cpu_ns=0 '
                             'gpu_ns=10 timestamp_available=1')
        lines.append('END status=passed failures=0')
        self.raw = ('\n'.join(lines)+'\n').encode()
        self.provenance = {'hashes': [{'path': name, 'sha256': str(i)*64}
                                    for i, name in enumerate(('main.c', 'probe.comp',
                                                              'libvulkan_radeon.ps5.a', 'probe_spv.h'), 1)]}

    def test_complete_log_is_scoped_to_microbench(self):
        result = module.summarize(self.raw, self.provenance)
        self.assertTrue(result['exact_integer_readback'])
        self.assertFalse(result['inference_measured'])
        self.assertFalse(result['GPU_timestamp_accuracy_verified'])
        self.assertEqual([x['samples'] for x in result['cases']], [31]*3)

    def test_failed_incomplete_or_corrupt_logs_rejected(self):
        for bad in (self.raw.replace(b'passed failures=0', b'failed failures=1'),
                    self.raw[:self.raw.rfind(b'END')],
                    self.raw.replace(b'mismatches=0', b'mismatches=1', 1),
                    self.raw.replace(b'gpu_ns=10', b'gpu_ns=40', 1),
                    self.raw.replace(b'index=5 ', b'index=4 ', 1),
                    self.raw.replace(b'wall_ns=30', b'wall_ns=31', 1)):
            with self.subTest(bad=bad[-80:]), self.assertRaises(AssertionError):
                module.summarize(bad, self.provenance)

    def test_comparison_never_adopts(self):
        control = module.summarize(self.raw, self.provenance)
        candidate = dict(control, driver_archive_sha256='f'*64)
        result = module.compare(control, candidate)
        self.assertFalse(result['driver_adopted'])
        self.assertFalse(result['inference_speedup_proven'])
        with self.assertRaises(AssertionError):
            module.compare(control, dict(candidate, spirv_header_sha256='e'*64))

    def test_version2_requires_successful_fence_poll_samples(self):
        raw = self.raw.replace(b'BEGIN build=', b'BEGIN code=vulkan-minimal-v2 build=')
        with self.assertRaises(AssertionError):
            module.summarize(raw, self.provenance)
        polls = ''.join(f'FENCE_POLL phase={"warmup" if i<6 else "warm"} '
                        f'index={i} queries=10000 wall_ns=100000 result=0\n' for i in range(37))
        raw = raw.replace(b'END status=', polls.encode()+b'END status=')
        self.assertEqual(module.summarize(raw, self.provenance)['fence_poll']['median_ns_per_query'], 10)
        with self.assertRaises(AssertionError):
            module.summarize(raw.replace(b'result=0', b'result=1', 1), self.provenance)


if __name__ == '__main__':
    unittest.main()
