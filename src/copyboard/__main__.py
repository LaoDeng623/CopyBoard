from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

from copyboard.app import CopyBoardApp
from copyboard.storage import CopyBoardStore


def smoke_test() -> int:
    path = Path(tempfile.gettempdir()) / "copyboard-smoke-data.json"
    if path.exists():
        path.unlink()

    store = CopyBoardStore(path)
    item = store.add_item("smoke", "secret text", visible=False)
    if store.get_secret(item.id) != "secret text":
        return 2
    if store.list_items()[0].visible is not False:
        return 5
    store.set_item_visible(item.id, True)
    if store.list_items()[0].visible is not True:
        return 6
    store.update_item(item.id, "smoke 2", "changed", visible=False)
    if store.get_secret(item.id) != "changed":
        return 3
    if store.list_items()[0].visible is not False:
        return 7
    store.delete_item(item.id)
    if store.list_items():
        return 4
    path.unlink(missing_ok=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="CopyBoard")
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()

    if args.smoke_test or os.environ.get("COPYBOARD_SMOKE_TEST") == "1":
        return smoke_test()

    app = CopyBoardApp()
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
