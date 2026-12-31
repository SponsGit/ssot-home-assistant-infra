import unittest

import offline_worker08 as worker


class ReaderPath(unittest.TestCase):
    def test_exact_restore_and_drift(self):
        review = str(worker.Path(worker.__file__).resolve().parent)
        original = ['/usr/lib/python3.12', str(worker.ENV / worker.rt.ENV)]
        paths = [review, *original]
        worker.close_bootstrap(paths)
        self.assertEqual(paths, original)
        for altered in ([review, review, *original], ['/tmp', review], []):
            self.assertRaises(worker.b.Hold, worker.close_bootstrap, altered)
