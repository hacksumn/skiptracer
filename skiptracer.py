#!/usr/bin/env python3
"""Skiptracer CLI entry point."""
import builtins as bi


def main():
    """Initialize session state only when the CLI is invoked."""
    bi.search_string = None
    bi.lookup = None
    bi.output = None
    bi.outdata = {}
    bi.webproxy = None
    bi.proxy = None
    bi.debug = False
    try:
        from plugins.menus import menus
        menus().intromenu()
    except (KeyboardInterrupt, EOFError):
        print()
        return 0
    except Exception as exc:
        print("Failed to launch menu: {}".format(type(exc).__name__))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
