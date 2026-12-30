"""tuname.py -- compatibility facade delegating TU naming to `tubuild.py`.

A TU is named after its `.cpp` stem, and its object is `build/<TU>.o`. For a stem shared by
multiple `src/**/*.cpp` files, the TU name becomes `<parent dir>_<stem>`.

`tools/cc.sh` applies the same rule in bash; keep the two in sync.
"""
from tubuild import REPO, _stems, obj_path, src_for_tu, tu_name

__all__ = ["REPO", "_stems", "obj_path", "src_for_tu", "tu_name"]
