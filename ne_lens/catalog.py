# SPDX-License-Identifier: GPL-3.0-only
import json
from pathlib import Path
LIB=json.loads(Path(__file__).with_name("lenses.json").read_text(encoding="utf8"))

def label(item):
    return "{name} {mm} mm {unit}{stop:g}".format(**item)

OPTIONS=[("CUSTOM","Custom mm","Manual focal length",0)]
for key,item in LIB.items():
    i,f=key[1:].split('_')
    OPTIONS.append((key,label(item),item['evidence']+" reference",10000*(int(i)+1)+int(f)))

def selection(scene,k):
    return LIB.get(getattr(scene,'ne_id_'+k))

FAMILIES = ["ARRI Signature", "ARRI / ZEISS Master", "ARRI / ZEISS Ultra",
            "RED Pro", "Canon K35", "ZEISS Super Speed", "Soviet vintage"]
GATES = [('SOURCE', 'Use source camera', 'Preserve sensor fit and dimensions'),
         ('36', '36 mm width', 'Horizontal fit'),
         ('25', '25 mm width', 'Horizontal fit'),
         ('CUSTOM', 'Custom width', 'Horizontal fit'),
         ('27.99','ARRI ALEXA 35 • 27.99 mm','4.6K open gate width'),
         ('36.70','ARRI ALEXA Mini LF • 36.70 mm','4.5K open gate width'),
         ('27.03','RED KOMODO 6K • 27.03 mm','Sensor width'),
         ('40.96','RED V-RAPTOR 8K VV • 40.96 mm','Sensor width')]


def matches(scene):
    terms = scene.ne_query.casefold().split()
    return sorted(((key, item) for key, item in LIB.items()
                   if (scene.ne_family == 'ALL' or key.split('_')[0] == scene.ne_family)
                   and (scene.ne_shelf=='ALL' or
                        (scene.ne_shelf=='FAV' and key in scene.ne_stars.split()) or
                        (scene.ne_shelf=='OLD' and key.startswith(('L4_', 'L5_', 'L6_'))) or
                        (scene.ne_shelf=='MOD' and key.startswith(('L0_', 'L1_', 'L2_', 'L3_'))))
                   and all(t in label(item).casefold() for t in terms)),
                  key=lambda pair: pair[1]['mm'])


def gate_width(scene):
    if scene.ne_gate == 'SOURCE':
        return None
    if scene.ne_gate == 'CUSTOM':
        return scene.ne_width
    return float(scene.ne_gate)
