"""Piecewise DC screening, not SPICE or physical qualification. SI units."""
from itertools import product

def evaluate(v, vd=.25, vf=1.2, vb1=.7, vb2=.65, beta1=100, beta2=100, rb=10000, rs=100, vce_min=.2):
    if v <= 0:
        raise ValueError('reverse/open excluded from forward model')
    a=v-vd
    # Q2 off, Q1 forward-active assumption.
    e=max(0,(a-vb1)*rs/(rs+rb/(beta1+1)))
    if e < vb2:
        ib=max(0,e/rs/(beta1+1)); ib2=0; ic2=0
    else:
        e=vb2
        irb=max(0,(a-vb1-e)/rb)
        ib2=max(0,(irb-e/rs/(beta1+1))/(beta2+1/(beta1+1)))
        ib=(e/rs+ib2)/(beta1+1); ic2=beta2*ib2
    ic=beta1*ib; vce=a-vf-e
    return dict(led_A=ic, input_A=ic+ib+ic2, q1_W=max(0,vce)*ic+vb1*ib,
                q2_W=(vb1+e)*ic2+e*ib2, rb_W=(ib+ic2)**2*rb,
                rs_W=e*e/rs, compliance=vce>=vce_min)

def corners(v):
    return [evaluate(v,*p) for p in product((.15,.45),(1.,1.4),(.55,.85),(.5,.8),(40,200),(40,200),(9900,10100),(99,101))]

def open_r1(pull=None, supply=5, gate=0, bias_current=0):
    # Positive bias_current means net current injected into the sense node.
    g=1/10000+1/33000+1/10000000+(0 if pull is None else 1/(330000+pull))
    s=(supply/33000+gate/10000000+bias_current)/g
    return s, s if pull is None else s*pull/(330000+pull)

if __name__=='__main__':
    for v in (3.0,3.3,5,12,19.2,24,28.8):
        c=corners(v); print(v, len(c), min(x['led_A'] for x in c)*1000,max(x['led_A'] for x in c)*1000,max(x['q1_W'] for x in c),sum(not x['compliance'] for x in c))
    for p in (None,1000000,470000,330000):print('open',p,open_r1(p,5,4.95))
