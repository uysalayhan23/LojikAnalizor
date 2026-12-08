"""Page-local observed edge navigation; reuse the existing timing engine."""
from bisect import bisect_right
from timing_core import edges
from event_core import PERIOD_US


class EdgeIndex:
    def __init__(self, segments):
        self.blocks=[]
        for segment in segments:
            if not self.blocks or self.blocks[-1][-1][1]!=segment[0]:self.blocks.append([])
            self.blocks[-1].append(segment)
        self.starts=[b[0][0] for b in self.blocks]
        self.cache={}

    def block_at(self,tick):
        i=bisect_right(self.starts,tick)-1
        if i<0:return None
        end=self.blocks[i][-1][1]
        return i if tick<end or (i==len(self.blocks)-1 and tick==end) else None

    def channel_edges(self,block,channel):
        key=(block,channel)
        if key not in self.cache:self.cache[key]=tuple(edges(self.blocks[block],channel))
        return self.cache[key]

    def choices(self,tick,channel,polarity=None):
        i=self.block_at(tick)
        if i is None:return ()
        return tuple(e for e in self.channel_edges(i,channel) if polarity is None or e[1]==polarity)

    def nearest(self,tick,channel,polarity,lo,hi):
        candidates=[e for e in self.choices(tick,channel,polarity) if lo<=e[0]<hi]
        return min(candidates,key=lambda e:(abs(e[0]-tick),e[0]),default=None)

    def adjacent(self,tick,channel,polarity,direction):
        choices=self.choices(tick,channel,polarity)
        if direction==-1:return next((e for e in reversed(choices) if e[0]<tick),None)
        if direction==1:return next((e for e in choices if e[0]>tick),None)
        raise ValueError('Invalid direction')

    def at(self,tick,channel):
        return next((s for t,s in self.choices(tick,channel) if t==tick),None)

    def measurement_block(self,left,right):
        i=self.block_at(left)
        if i is None or not left<right<=self.blocks[i][-1][1]:raise ValueError('No contiguous observed measurement')
        return self.blocks[i]

    def interval(self,a,b,channel):
        lo,hi=sorted((a,b));self.measurement_block(lo,hi)
        first,last=self.at(lo,channel),self.at(hi,channel)
        es=[e for e in self.choices(lo,channel) if lo<=e[0]<=hi]
        kind='span'
        if first is not None and last is not None:
            if len(es)==2:kind='high' if first else 'low'
            elif len(es)==3 and first==last:kind='period'
        return dict(ticks=hi-lo,us=(hi-lo)*PERIOD_US,edges=len(es),kind=kind,first=first,last=last)

    def pair(self,a,b,channel_a,channel_b,polarity_a=None,polarity_b=None):
        """Signed difference of two actual edges in the same observed block."""
        ia,ib=self.block_at(a),self.block_at(b)
        if ia is None or ia!=ib:raise ValueError('No contiguous observed edge pair')
        pa,pb=self.at(a,channel_a),self.at(b,channel_b)
        if pa is None or pb is None:raise ValueError('Both cursors must be observed edges')
        if (polarity_a is not None and pa!=polarity_a) or (polarity_b is not None and pb!=polarity_b):
            raise ValueError('Edge direction mismatch')
        kind=('same_edge' if channel_a==channel_b else 'same_tick') if a==b else ('after' if b>a else 'before')
        return dict(ticks=b-a,us=(b-a)*PERIOD_US,kind=kind,a=pa,b=pb)
