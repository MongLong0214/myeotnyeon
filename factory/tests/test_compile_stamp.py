"""--from <stage after compile> refuses when the spec changed since the last compile.
  .venv/bin/python -m unittest factory.tests.test_compile_stamp"""
import contextlib, io, json, sys, tempfile, unittest
from pathlib import Path
W = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(W))
from factory import make_short  # noqa: E402


class CompileStamp(unittest.TestCase):
    def build(self, d):
        spec = Path(d) / 'zz.json'
        spec.write_text(json.dumps({'id': 'zz', 'locale': 'en', 'variant': 'B', 'lines': []}))
        b = make_short.Build(spec)
        b.P = Path(d) / 'pkg'
        return b, spec

    def test_unchanged_spec_runs_changed_spec_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            b, spec = self.build(d)
            b.write_compile_stamp()
            self.assertTrue((b.P / 'compile.json').exists())
            self.assertIsNone(b.stale_compile())
            spec.write_text(json.dumps({'id': 'zz', 'locale': 'en', 'variant': 'B', 'lines': [{'id': 'L01'}]}))
            why = make_short.Build(spec)
            why.P = b.P
            self.assertIn('spec changed since compile; run --from compile', why.stale_compile())

    def test_run_from_render_returns_2_and_does_not_run_a_step(self):
        with tempfile.TemporaryDirectory() as d:
            b, spec = self.build(d)
            b.write_compile_stamp()
            spec.write_text(json.dumps({'id': 'zz', 'locale': 'en', 'variant': 'B', 'lines': [{'id': 'L01'}]}))
            b2 = make_short.Build(spec)
            b2.P = b.P
            b2.s_render = lambda: self.fail('render must not run on a stale compile')
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = b2.run('render', 'render')
            self.assertEqual(rc, 2)
            self.assertIn('spec changed since compile; run --from compile', err.getvalue())

    def test_no_stamp_is_a_note_not_a_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            b, _ = self.build(d)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertIsNone(b.stale_compile())


if __name__ == '__main__':
    unittest.main()
