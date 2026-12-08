"""Ranked observed deviations and source-verified selected-group evidence."""
import csv
import io
import wave_group_review as groups
import wave_review as review
import wave_policy as policy
import wave_service as service

SCHEMA = 'LA43-R17/1'
HEADER = ('schema','row_type','label','a_channel_1based','a_edge','b_channel_1based','b_edge',
          'count','pass_count','outside_count','unconfigured_count','observed_min_us','observed_max_us',
          'min_nominal_us','max_nominal_us','outside_rank','signed_deviation_us','measurement_status',
          'source_path','source_sha256','record_version','page_1based','a_tick','b_tick','signed_ticks',
          'nominal_us','period_us','relation','note','scope')


def rank(results,policies,key):
    summaries=groups.summarize(results,policies)
    if not any(g['key']==key for g in summaries):raise ValueError('Unknown review group')
    ranked=[]
    for ordinal,result in enumerate(results):
        row=result['row']
        if review.group(row)!=key or result['status']!='OUTSIDE':continue
        lo,hi=result['min_us'],result['max_us'];value=row['us']
        deviation=value-lo if value<lo else value-hi
        ranked.append(dict(row=row,deviation=deviation,ordinal=ordinal))
    ranked.sort(key=lambda r:(-abs(r['deviation']),r['ordinal']))
    return [dict(r,rank=i+1) for i,r in enumerate(ranked)]


def report(rows,policies,key,destination,cancelled=lambda:False):
    policies=policy.merge({},policies);written=0
    def encode(rs,indices):
        nonlocal written
        results=[dict(row=r,**review.classify(r,policies)) for r in rs]
        g=next((g for g in groups.summarize(results,policies) if g['key']==key),None)
        if g is None:raise ValueError('Unknown review group')
        ranked=rank(results,policies,key);outside={r['ordinal']:r for r in ranked}
        label,ca,pa,cb,pb=key
        lo,hi=g['bounds'] if g['bounds'] is not None else (None,None)
        common=dict(schema=SCHEMA,label=service.csv_text(label),a_channel_1based=ca+1,a_edge='rising' if pa else 'falling',b_channel_1based=cb+1,b_edge='rising' if pb else 'falling',min_nominal_us=lo,max_nominal_us=hi,scope='saved observed nominal pairs; not physical safety or causality')
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=HEADER);writer.writeheader()
        writer.writerow(dict(common,row_type='SUMMARY',count=g['count'],pass_count=g['PASS'],outside_count=g['OUTSIDE'],unconfigured_count=g['NOT_CONFIGURED'],observed_min_us=g['min'],observed_max_us=g['max'],signed_deviation_us=g['deviation']))
        order=[r['ordinal'] for r in ranked]+[i for i,r in enumerate(rs) if review.group(r)==key and i not in outside]
        for i in order:
            r=rs[i];item=outside.get(i);status=results[i]['status']
            writer.writerow(dict(common,row_type='OUTSIDE' if item else 'OBSERVED',outside_rank=item['rank'] if item else None,signed_deviation_us=item['deviation'] if item else None,measurement_status=status,source_path=service.csv_text(r['path']),source_sha256=r['sha256'],record_version=indices[i].version,page_1based=r['page']+1,a_tick=r['a'],b_tick=r['b'],signed_ticks=r['ticks'],nominal_us=r['us'],period_us=r['period_us'],relation=r['kind'],note=service.csv_text(r.get('note',''))))
        written=1+len(order)
        return stream.getvalue().encode('utf-8-sig')
    service._publish(rows,destination,encode,cancelled)
    return written
