"""Per-record comparison of verified saved nominal pairs, never pooled by filename."""
import csv
import io
import wave_group_review as groups
import wave_review as review
import wave_policy as policy
import wave_service as service

SCHEMA = 'LA43-R18/1'
HEADER = ('schema','label','a_channel_1based','a_edge','b_channel_1based','b_edge',
          'source_path','source_sha256','record_version','count','pass_count','outside_count',
          'unconfigured_count','observed_min_us','observed_max_us','min_nominal_us','max_nominal_us',
          'worst_signed_deviation_us','worst_page_1based','worst_a_tick','worst_b_tick','worst_nominal_us','scope')


def compare(results,policies,key):
    policies=policy.merge({},policies)
    if not any(g['key']==key for g in groups.summarize(results,policies)):
        raise ValueError('Unknown review group')
    partitions={}
    for result in results:
        row=result['row']
        if review.group(row)==key:
            partitions.setdefault((row['path'],row['sha256']),[]).append(result)
    selected={key:policies[key]} if key in policies else {}
    records=[]
    for identity,items in sorted(partitions.items()):
        g=groups.summarize(items,selected)[0]
        # Retain every actual observation; source-local worst is the initial UI choice.
        records.append(dict(g,identity=identity,items=items))
    return records


def report(rows,policies,key,destination,cancelled=lambda:False):
    policies=policy.merge({},policies);written=0
    def encode(rs,indices):
        nonlocal written
        results=[dict(row=r,**review.classify(r,policies)) for r in rs]
        records=compare(results,policies,key)
        if not records:raise ValueError('No observed recording in selected group')
        versions={(r['path'],r['sha256']):index.version for r,index in zip(rs,indices)}
        label,ca,pa,cb,pb=key
        stream=io.StringIO(newline='');writer=csv.writer(stream);writer.writerow(HEADER)
        for g in records:
            path,digest=g['identity'];worst=g['worst'];lo,hi=g['bounds'] or (None,None)
            writer.writerow((SCHEMA,service.csv_text(label),ca+1,'rising' if pa else 'falling',cb+1,'rising' if pb else 'falling',
                             service.csv_text(path),digest,versions[g['identity']],g['count'],g['PASS'],g['OUTSIDE'],g['NOT_CONFIGURED'],
                             g['min'],g['max'],lo,hi,g['deviation'],worst['page']+1 if worst else None,worst['a'] if worst else None,
                             worst['b'] if worst else None,worst['us'] if worst else None,'saved observed nominal pairs; not physical safety or causality'))
        written=len(records)
        return stream.getvalue().encode('utf-8-sig')
    service._publish(rows,destination,encode,cancelled)
    return written
