"""Tests for generic menu control and CLI exit status; no provider calls."""
import builtins
import contextlib
import importlib
import io
import sys
import types
import unittest
from unittest.mock import Mock, patch

from plugins.menu_loop import run_menu


class MenuLoopTests(unittest.TestCase):
    def test_many_invalid_selections_do_not_recurse(self):
        render, write = Mock(), Mock()
        read = Mock(side_effect=["bad"] * 1500 + ["99"])
        run_menu(render, {}, read=read, write=write)
        self.assertEqual(render.call_count, 1501)
        self.assertEqual(write.call_count, 1500)

    def test_dispatch_and_back(self):
        action = Mock()
        run_menu(Mock(), {5: action}, read=Mock(side_effect=["5", "99"]), write=Mock())
        action.assert_called_once_with()

    def test_eof(self):
        run_menu(Mock(), {}, read=Mock(side_effect=EOFError), write=Mock())

    def test_unknown_option(self):
        write = Mock()
        run_menu(Mock(), {}, read=Mock(side_effect=["42", "99"]), write=write)
        write.assert_called_once_with("Invalid selection.")

    def test_error_is_visible_without_leaking_exception_text(self):
        action = Mock(side_effect=RuntimeError("synthetic secret"))
        write = Mock()
        run_menu(Mock(), {1: action}, read=Mock(side_effect=["1", "99"]), write=write)
        write.assert_called_once_with("Menu operation failed (RuntimeError).")

    def test_eof_in_submenu(self):
        read = Mock(side_effect=["1"])
        run_menu(Mock(), {1: Mock(side_effect=EOFError)}, read=read, write=Mock())
        read.assert_called_once()


class EntryPointTests(unittest.TestCase):
    def invoke(self, exception=None):
        import skiptracer
        fake = types.ModuleType("plugins.menus")
        fake.menus = Mock()
        fake.menus.return_value.intromenu.side_effect = exception
        keys = ["search_string", "lookup", "output", "outdata", "webproxy", "proxy", "debug"]
        with contextlib.ExitStack() as stack:
            for key in keys:
                stack.enter_context(patch.object(builtins, key, None, create=True))
            stack.enter_context(patch.dict(sys.modules, {"plugins.menus": fake}))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            result = skiptracer.main()
            self.assertEqual(builtins.outdata, {})
        return result

    def test_import_does_not_reset_state(self):
        import skiptracer
        with patch.object(builtins, "outdata", {"fixture": 1}, create=True):
            importlib.reload(skiptracer)
            self.assertEqual(builtins.outdata, {"fixture": 1})

    def test_clean_exit(self):
        self.assertEqual(self.invoke(), 0)

    def test_interrupt(self):
        self.assertEqual(self.invoke(KeyboardInterrupt()), 0)

    def test_startup_error(self):
        self.assertEqual(self.invoke(RuntimeError()), 1)


if __name__ == "__main__":
    unittest.main()
