"""Build the legacy Blender installer without importing Blender."""
import ast
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'ne_lens'


def build():
    info=ast.literal_eval(ast.parse((SRC/'__init__.py').read_text('utf-8')).body[0].value)
    version='_'.join(map(str,info['version']))
    output=ROOT/f'NE_Lens_{version}_rc1.zip'
    files=sorted(SRC.glob('*.py'))+[SRC/f for f in ('lenses.json','framing.zip','LICENSE')]
    files.extend(SRC/'stage_assets'/f for f in (
        'LeePerrySmith.glb','Map-COL.jpg','Infinite-Level_02_Tangent_SmoothUV.jpg','CREDITS.md'))
    assert (SRC/'LICENSE').read_bytes()==(ROOT/'LICENSE').read_bytes()
    with ZipFile(output,'w') as archive:
        for path in files:
            meta=ZipInfo(path.relative_to(ROOT).as_posix(),(2026,1,1,0,0,0))
            meta.create_system=3
            meta.external_attr=0o100644<<16
            archive.writestr(meta,path.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
    print(hashlib.sha256(output.read_bytes()).hexdigest(),output.name)
    return output


if __name__=='__main__':
    build()
