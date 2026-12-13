"""Generic iterative menu control; independent of lookup providers."""


def run_menu(render, dispatch, exit_choice=99, read=None, write=None):
    """Render a menu until exit or EOF without growing the call stack."""
    if read is None:
        read = input
    if write is None:
        write = print
    while True:
        render()
        try:
            choice = int(read("\nSelect: "))
        except EOFError:
            return
        except ValueError:
            write("Invalid selection.")
            continue
        if choice == exit_choice:
            return
        action = dispatch.get(choice)
        if action is None:
            write("Invalid selection.")
            continue
        try:
            action()
        except EOFError:
            return
        except Exception as exc:
            # Avoid printing potentially sensitive identifiers in exception text.
            write("Menu operation failed ({}).".format(type(exc).__name__))
