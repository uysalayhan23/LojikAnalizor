"""Integer-tick viewport of one observed recording page, never an acquisition."""
from fractions import Fraction


class Viewport:
    def __init__(self, segments):
        self.segments = tuple(segments)
        last = None
        for a,b,state in self.segments:
            if not (type(a) is type(b) is type(state) is int and 0<=a<b and 0<=state<=255):
                raise ValueError('Invalid observed interval')
            if last is not None and a<last:raise ValueError('Overlapping intervals')
            last=b
        if not self.segments:raise ValueError('No observed interval')
        self.start=self.segments[0][0];self.end=self.segments[-1][1]
        self.fit()

    @property
    def span(self):return self.hi-self.lo

    @property
    def total(self):return self.end-self.start

    def fit(self):self.lo,self.hi=self.start,self.end

    def position(self, left, span):
        span=max(1,min(self.total,span));self.lo=max(self.start,min(self.end-span,left));self.hi=self.lo+span

    def zoom(self, inward, anchor=None):
        span=max(1,(self.span+1)//2) if inward else min(self.total,self.span*2)
        if anchor is None:anchor=(self.lo+self.hi)//2
        self.position(anchor-span//2,span)

    def pan(self, direction):self.position(self.lo+direction*max(1,self.span//2),self.span)

    def focus(self,tick):
        if not self.start<=tick<self.end or self.sample(tick) is None:raise ValueError('Unobserved focus')
        self.position(tick-self.span//2,self.span)

    def moveto(self, fraction):
        self.position(self.start+round(Fraction(str(fraction))*self.total),self.span)

    def fractions(self):return (self.lo-self.start)/self.total,(self.hi-self.start)/self.total

    def sample(self,tick):
        return next((s for a,b,s in self.segments if a<=tick<b),None)

    def snap(self,offset,width):
        """Nearest tick within visible half-open range; never snap across a gap."""
        if width<=0 or not 0<=offset<=width:return None
        tick=min(self.hi-1,self.lo+round(Fraction(offset,width)*self.span))
        return tick if self.sample(tick) is not None else None

    def visible(self):
        return [(max(a,self.lo),min(b,self.hi),s) for a,b,s in self.segments if a<self.hi and b>self.lo]

    def gaps(self):
        last=self.lo
        for a,b,_ in self.visible():
            if a>last:yield last,a
            last=b
        if last<self.hi:yield last,self.hi
