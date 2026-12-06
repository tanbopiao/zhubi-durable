import os
import subprocess
import sys
import tempfile
import unittest

from zhubi_durable import DurableTask, load_task


def make_steps(runs, fail_at=None, crash_at=None):
    def step(name):
        def fn(state):
            runs.append(name)
            if fail_at == name:
                raise ValueError(name + " 失败")
            if crash_at == name:
                os._exit(9)  # 模拟工位被杀
            state.data["seen"] = state.data.get("seen", []) + [name]
        return fn
    return {"s1": step("s1"), "s2": step("s2"), "s3": step("s3")}


class TestZhubi(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="zhubi-test-")

    def test_full_run(self):
        runs = []
        t = DurableTask("t1", make_steps(runs), self.dir)
        st = t.run()
        self.assertEqual(st.done, ["s1", "s2", "s3"])
        self.assertEqual(runs, ["s1", "s2", "s3"])

    def test_resume_skips_done(self):
        runs = []
        t = DurableTask("t2", make_steps(runs, fail_at="s2"), self.dir)
        st = t.run()
        self.assertEqual(st.failed_step, "s2")
        self.assertEqual(st.done, ["s1"])
        # 修复后续跑：s1 不重跑
        t2 = load_task("t2", make_steps(runs), self.dir)
        st2 = t2.run()
        self.assertEqual(st2.done, ["s1", "s2", "s3"])
        self.assertEqual(runs, ["s1", "s2", "s2", "s3"])  # s1 只跑过一次

    def test_crash_then_resume(self):
        # 工位被杀须在子进程模拟：os._exit 不拖累本测试进程
        crash_dir = os.path.join(self.dir, "crash")
        code = (
            "import os, sys\n"
            "sys.path.insert(0, %r)\n"
            "from zhubi_durable import DurableTask\n"
            "def s1(st): st.data['seen'] = ['s1']\n"
            "def s2(st): os._exit(9)\n"
            "def s3(st): pass\n"
            "DurableTask('t3', {'s1': s1, 's2': s2, 's3': s3}, %r).run()\n"
        ) % (os.path.abspath("zhubi_durable/.."), crash_dir)
        subprocess.run([sys.executable, "-c", code], timeout=30)
        # 崩溃后检查点仍在（s1 已封存），换新工位续跑
        runs = []
        t2 = load_task("t3", make_steps(runs), crash_dir)
        st = t2.run()
        self.assertEqual(st.done, ["s1", "s2", "s3"])
        self.assertEqual(runs, ["s2", "s3"])  # s1 不重跑

    def test_single_writer_guard(self):
        runs = []
        DurableTask("t4", make_steps(runs), self.dir)
        lock = os.path.join(self.dir, "t4", "zhubi-worker.pid")
        with open(lock, "w") as f:
            f.write(str(os.getpid()))  # 伪装活着的旧工位（本进程）
        t = DurableTask("t4", make_steps(runs), self.dir)
        with self.assertRaises(RuntimeError) as cm:
            t.run()
        self.assertIn("旧工位", str(cm.exception))

    def test_force_bypasses_guard(self):
        runs = []
        DurableTask("t5", make_steps(runs), self.dir)
        lock = os.path.join(self.dir, "t5", "zhubi-worker.pid")
        with open(lock, "w") as f:
            f.write(str(os.getpid()))
        t = DurableTask("t5", make_steps(runs), self.dir)
        st = t.run(force=True)
        self.assertEqual(st.done, ["s1", "s2", "s3"])

    def test_status_projection(self):
        runs = []
        t = DurableTask("t6", make_steps(runs, fail_at="s3"), self.dir)
        t.run()
        s = t.status()
        self.assertEqual(s["done"], ["s1", "s2"])
        self.assertEqual(s["remaining"], ["s3"])
        self.assertEqual(s["failed_step"], "s3")

    def test_state_persists_across_handles(self):
        runs = []
        DurableTask("t7", make_steps(runs, fail_at="s2"), self.dir).run()
        t = load_task("t7", make_steps(runs), self.dir)
        self.assertEqual(t.load().done, ["s1"])
        self.assertEqual(t.load().data["seen"], ["s1"])  # 自定义数据随检查点封存


if __name__ == "__main__":
    unittest.main()
