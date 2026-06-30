import os, zipfile
from pathlib import Path

root = Path(r'D:\trae\HK_NewsStock')
out_path = root / 'HK_NewsStock.zip'
exclude_dirs = {'node_modules', '__pycache__', '.git', 'dist'}
exclude_files = {'hkipo.db'}

if out_path.exists():
    out_path.unlink()

count = 0
with zipfile.ZipFile(str(out_path), 'w', zipfile.ZIP_DEFLATED) as zf:
    for dirpath, dirnames, filenames in os.walk(str(root)):
        # Skip excluded dirs
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
        for fn in filenames:
            if fn in exclude_files:
                continue
            fp = os.path.join(dirpath, fn)
            arcname = os.path.relpath(fp, str(root))
            zf.write(fp, arcname)
            count += 1

sz = out_path.stat().st_size
print(f'Created: {out_path}')
print(f'Files: {count}')
print(f'Size: {sz/1024:.1f} KB')