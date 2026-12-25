import os,sys
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
X=base+'/box'; os.makedirs(X+'/run')
def nest(place,deep=3000):
    os.makedirs(place); here=os.getcwd(); os.chdir(place)
    for _ in range(deep): os.mkdir('a'); os.chdir('a')
    os.chdir(here)
nest(X+'/run/deep'); state=ended('deep',box=X,run=X+'/run/deep'); began=time.monotonic(); check('a window with thousands of nested folders is over',boxes.end(state) is True and boxes.gone(X+'/run/deep') and boxes.gone(state)); took=time.monotonic()-began; check(f'deleting them does not take long ({took:.0f} s)',took<30)
nest(X+'/run/deep2'); states=[ended('a1',box=X,run=3),ended('a2',box=X,run=X+'/run/deep2'),ended('a3',box=X,run=X+'/run/plain')]; put(states[0]+'/note.json','{'); states.append(ended('a0',box=X,run=3)); check('a window that cannot be cleaned up does not stop the others, and is named',boxes.sweep(base)==[states[3],states[0]] and [boxes.gone(s) for s in states]==[False,True,True,False]); [shutil.rmtree(states[i]) for i in (0,3)]
done()
