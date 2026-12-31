"""Apply the pinned pagable 0.4.1 layout assertion for 32-bit Android.

Android's 32-bit ABI packs PagableArcInner into 10 usizes, while the
generic 32-bit assertion expects 12. Fail closed if the pinned source
layout or crate version changes.
"""
from pathlib import Path
import os

home = Path(os.environ["CARGO_HOME"]).resolve()
matches = list((home / "registry" / "src").glob("*/pagable-0.4.1/src/pagable_arc.rs"))
if len(matches) != 1:
    raise SystemExit(f"Expected one pinned pagable source, found {len(matches)}")
path = matches[0]
original = path.read_text()
old = '''#[cfg(target_pointer_width = "32")]
static_assertions::assert_eq_size!(PagableArcInner<[usize; 4]>, [usize; 12]);'''
new = '''#[cfg(all(target_pointer_width = "32", not(target_os = "android")))]
static_assertions::assert_eq_size!(PagableArcInner<[usize; 4]>, [usize; 12]);
#[cfg(all(target_pointer_width = "32", target_os = "android"))]
static_assertions::assert_eq_size!(PagableArcInner<[usize; 4]>, [usize; 10]);'''
if original.count(old) != 1 or "pagable-0.4.1" not in str(path):
    raise SystemExit("Unexpected pagable 0.4.1 source; refusing overlay")
path.write_text(original.replace(old, new))
print(path)
