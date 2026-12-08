"""Summaries of verified nominal reviews, not population or safety statistics."""
import wave_review as review
import wave_policy as policy


def summarize(results,policies):
    policies=policy.merge({},policies)
    groups={k:dict(key=k,count=0,PASS=0,OUTSIDE=0,NOT_CONFIGURED=0,min=None,max=None,worst=None,deviation=None,bounds=v) for k,v in policies.items()}
    for result in results:
        row=result['row'];key=review.group(row)
        expected=review.classify(row,policies)
        if any(result.get(k)!=v for k,v in expected.items()):raise ValueError('Review snapshot differs from policy')
        g=groups.setdefault(key,dict(key=key,count=0,PASS=0,OUTSIDE=0,NOT_CONFIGURED=0,min=None,max=None,worst=None,deviation=None,bounds=None))
        value=row['us'];g['count']+=1;g[result['status']]+=1
        g['min']=value if g['min'] is None else min(g['min'],value)
        g['max']=value if g['max'] is None else max(g['max'],value)
        if result['status']=='OUTSIDE':
            lo,hi=g['bounds'];delta=value-lo if value<lo else value-hi
            # Stable first-in-snapshot tie resolution.
            if g['deviation'] is None or abs(delta)>abs(g['deviation']):
                g['deviation']=delta;g['worst']=row
    return [groups[k] for k in sorted(groups)]
