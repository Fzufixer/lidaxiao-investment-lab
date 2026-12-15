"""Build an updated local skill using the original study assets without republishing them."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'lidaxiao-investment-lab.zip'
DIGEST = '949f0d7f58b9a03b295a89d62dd9f4f78bd3bab86e6067d8823a682858e8a534'


def main():
    if sha256(BASE.read_bytes()).hexdigest() != DIGEST:
        raise SystemExit('Unexpected base archive. Check the original file before building.')
    out = ROOT / 'dist/lidaxiao-investment-lab.zip'
    out.parent.mkdir(exist_ok=True)
    with ZipFile(BASE) as old, ZipFile(out, 'w', ZIP_DEFLATED) as new:
        for name in old.namelist():
            if name in ('SKILL.md', 'agents/openai.yaml', 'README.md', 'README.en.md'):
                new.write(ROOT / name, name)
            elif not name.endswith('/'):
                new.writestr(name, old.read(name))
        for name in ('scripts/live.py', 'scripts/test_live.py', 'references/live.md'):
            new.write(ROOT / name, name)
    print(out)


if __name__ == '__main__':
    main()
