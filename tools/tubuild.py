"""tubuild.py -- TU naming, object paths, libflags.tsv resolution, and compile adapter.

Caches the `src/` stem scan and `tools/libflags.tsv` parse once per process so `match.py`,
`progress.py`, `fnindex.py`, and `tuname.py` share one source of truth.
"""
import functools
import os
import subprocess
from typing import NamedTuple

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LIBFLAGS_TSV = os.path.join(REPO, 'tools', 'libflags.tsv')
CC_SCRIPT = os.path.join(REPO, 'tools', 'cc.sh')


class CompileResult(NamedTuple):
    src: str
    obj_path: str
    returncode: int
    stderr: str
    stdout: str = ""


@functools.lru_cache(maxsize=4)
def _stems_for(repo):
    """stem -> sorted list of repo-relative .cpp paths under `<repo>/src/`."""
    out = {}
    src_root = os.path.join(repo, 'src')
    for root, dirs, files in os.walk(src_root):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in sorted(files):
            if f.endswith('.cpp'):
                out.setdefault(f[:-4], []).append(os.path.relpath(os.path.join(root, f), repo))
    for paths in out.values():
        paths.sort()
    return out


def _stems():
    """stem -> [repo-relative .cpp paths under src/] for REPO."""
    return _stems_for(REPO)


def clear_caches():
    """Clear cached `src/` stem scan and `libflags.tsv` table."""
    _stems_for.cache_clear()
    _load_libflags_cached.cache_clear()


def tu_name(src, *, repo=None):
    """`src/libsource/AURORA/aurmodel.cpp` -> `AURORA_aurmodel` (shared stem) or the plain stem."""
    stems = _stems_for(os.path.abspath(repo)) if repo is not None else _stems()
    stem = os.path.splitext(os.path.basename(src))[0]
    if len(stems.get(stem, ())) > 1:
        return os.path.basename(os.path.dirname(os.path.abspath(src))) + '_' + stem
    return stem


def obj_path(src, *, outdir="build", repo=None):
    """`<outdir>/<TU>.o` for a source path (repo-relative by default)."""
    return f"{outdir}/{tu_name(src, repo=repo)}.o"


def src_for_tu(tu, *, repo=None):
    """Inverse of tu_name: plain stem or `<dir>_<stem>` -> repo-relative .cpp, or None."""
    stems = _stems_for(os.path.abspath(repo)) if repo is not None else _stems()
    paths = stems.get(tu)
    if paths and len(paths) == 1:
        return paths[0]
    if '_' in tu:
        d, _, stem = tu.partition('_')
        for p in stems.get(stem, ()):
            if os.path.basename(os.path.dirname(p)) == d:
                return p
    return None


@functools.lru_cache(maxsize=4)
def _load_libflags_cached(tsv_path):
    """Parse `<tsv_path>` into a tuple of `(game, prefix, flags_str)` rows."""
    rows = []
    with open(tsv_path, encoding='utf-8') as fh:
        for line in fh:
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            parts = line.split('\t')
            if len(parts) < 3:
                continue
            rows.append((parts[0], parts[1], parts[2]))
    return tuple(rows)


def load_libflags(tsv_path=None):
    """Return cached `(game, prefix, flags_str)` rows from `tools/libflags.tsv` (or `tsv_path`)."""
    path = os.path.abspath(tsv_path) if tsv_path is not None else LIBFLAGS_TSV
    return _load_libflags_cached(path)


def _norm_rel(src):
    return src[2:] if src.startswith('./') else src


def resolve_flags(src, *, game="k2", flags_as=None, libflags=None, repo=None):
    """Resolve per-library compiler flags for `src` using `tools/libflags.tsv` rules.

    Longest matching path prefix wins; at equal prefix length a game-specific row (`k1`/`k2`)
    beats a wildcard row (`*`). Matches `tools/cc.sh`'s awk logic exactly.
    """
    rel = _norm_rel(flags_as if flags_as is not None else src)
    if not rel.startswith('src/'):
        stems = _stems_for(os.path.abspath(repo)) if repo is not None else _stems()
        stem = os.path.splitext(os.path.basename(src))[0]
        cands = stems.get(stem, ())
        if cands:
            parent_token = f"/{os.path.basename(os.path.dirname(src))}/"
            picked = cands[0]
            for c in cands:
                if parent_token in c:
                    picked = c
                    break
            rel = picked

    rows = libflags if libflags is not None else load_libflags()
    best_score = -1
    best_flags = ""
    for row_game, prefix, flags in rows:
        if (row_game == "*" or row_game == game) and rel.startswith(prefix):
            score = len(prefix) * 2 + (1 if row_game != "*" else 0)
            if score > best_score:
                best_score = score
                best_flags = flags
    return best_flags


def compile_tu(src, *, outdir="build", extra_cflags=None, runner=None, cc_script=None, env=None,
               repo=None):
    """Compile one TU via `tools/cc.sh` (or an injected `runner` adapter).

    `runner(cmd, capture_output=True, text=True, env=...)` returns a CompletedProcess-like
    object with `.returncode`, `.stderr`, and optionally `.stdout`.
    """
    run = runner if runner is not None else subprocess.run
    script = cc_script if cc_script is not None else CC_SCRIPT
    cmd = [script, src]
    proc_env = None
    if env is not None or outdir != "build" or extra_cflags:
        proc_env = dict(os.environ if env is None else env)
        if outdir != "build":
            proc_env["CC_OUTDIR"] = outdir
        if extra_cflags:
            existing = proc_env.get("EXTRA_CFLAGS", "")
            joined = " ".join(extra_cflags) if isinstance(extra_cflags, (list, tuple)) else str(extra_cflags)
            proc_env["EXTRA_CFLAGS"] = f"{existing} {joined}".strip()
    kwargs = {"capture_output": True, "text": True}
    if proc_env is not None:
        kwargs["env"] = proc_env
    r = run(cmd, **kwargs)
    return CompileResult(
        src=src,
        obj_path=obj_path(src, outdir=outdir, repo=repo),
        returncode=r.returncode,
        stderr=getattr(r, "stderr", "") or "",
        stdout=getattr(r, "stdout", "") or "",
    )
