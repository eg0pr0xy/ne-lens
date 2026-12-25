"""Run with Python 3 from repository root."""
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path

with ZipFile("NE_Lens_0_8_0.zip","w",ZIP_DEFLATED) as out:
    for name in ("__init__.py","optics.py","batch.py","studio.py","stage.py","pupil.py","framing.zip","lenses.json","LICENSE"):
        out.write(Path("ne_lens") / name)
    for name in ('LeePerrySmith.glb','Map-COL.jpg','Infinite-Level_02_Tangent_SmoothUV.jpg','CREDITS.md'):
        out.write(Path('ne_lens')/'stage_assets'/name)
