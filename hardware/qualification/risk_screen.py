"""LA08 screening, not device limits: R1 open-node margins and R2 fault stress."""
from itertools import product


def open_corners(pull, injection):
    """Return minimum and maximum ref minus sense with previously-high output.
    Positive margin means nominal comparator requests LOW. Injection is a
    deliberately assumed net current, not a specified part leakage limit.
    """
    margins=[]
    for supply,signs,offset in product((4.75,5.25),product((-1,1),repeat=7),(-.004,.004)):
        rin,rb,bias,fb,refb,reft,pd=[v*(1+s*t) for v,s,t in zip(
            (330000,10000,33000,10000000,10000,32400,pull or 1),signs,
            (.001,.001,.001,.01,.001,.001,.01))]
        g=1/rb+1/bias+1/fb+(1/(rin+pd) if pull is not None else 0)
        sense=(supply/bias+.99*supply/fb+injection)/g
        ref=supply*refb/(refb+reft)+offset
        margins.append(ref-sense)
    return min(margins),max(margins),len(margins)


def short_fault(v, vf=1.2, vd=.25, rs=100):
    """Hypothetical QP C-E short, ideal source, linear RS; not a fault rating."""
    i=max(0,(v-vf-vd)/rs)
    return i, i*i*rs


def collector_requirement(vcc=5.25, low=.3*4.75, pull=4700*.99):
    # Deliberately conservative independent supply / threshold corners.
    return (vcc-low)/pull


if __name__=='__main__':
    print('R1 open input at previous high: margins mV; injected current assumptions')
    for r in (None,330000,100000):
        for j in (-2e-6,0,2e-6,10e-6):
            lo,hi,n=open_corners(r,j)
            print(f'{r},{j*1e6:.1f},{lo*1000:.3f},{hi*1000:.3f},{n}')
    print('R2 28.8 V QP short',short_fault(28.8))
    print('Collector current requirement',collector_requirement())
