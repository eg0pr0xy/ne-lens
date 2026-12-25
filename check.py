"""Run from the checkout with Python 3 and Blender on PATH, or set BLENDER."""
import os,subprocess,tempfile
from pathlib import Path
from build import build,ROOT

if __name__=='__main__':
    path=build()
    for test in ('release_test','smoke','studio_test','batch_test','sequence_test','stage_test','pupil_test','optics'):
        with tempfile.TemporaryDirectory() as d:
            env=dict(os.environ,BLENDER_USER_SCRIPTS=d,BLENDER_USER_CONFIG=d,NE_TEST_SAMPLES='2',NE_TEST_OUTPUT=d)
            args=[env.get('BLENDER','blender'),'-b','--factory-startup','-t','8','--python-exit-code','1','-P','tests/'+test+'.py','--',str(path)]
            if test!='release_test':
                args=args[:-2]
            subprocess.run(args,cwd=ROOT,env=env,check=True)
            print('PASS',test,flush=True)
