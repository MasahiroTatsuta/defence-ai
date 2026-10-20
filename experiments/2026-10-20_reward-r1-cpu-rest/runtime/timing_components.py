"""保守時間の項目を失わず記録する。しきい値やモデル/RNGには触れない。stdlib。"""
import math

def components(official,native_callbacks,trace,setup,streams,events,construction):
    values=(official,native_callbacks,trace,setup,streams,events,construction)
    if not all(type(x) in (int,float) and math.isfinite(x) and x>=0 for x in values):
        raise ValueError('non-finite/negative timing component')
    # 旧workerと同じ項目を加算し、重複が疑われても勝手に引き算しない。
    upper=official+native_callbacks+trace+setup+streams+events+construction
    return dict(official=official,native_callbacks=native_callbacks,trace=trace,setup=setup,
        streams=streams,events=events,construction=construction,legacy_upper_bound=upper,
        under_unchanged_three_seconds=upper<3.0)


def instrument_stream(stream):
    import time
    original=stream.write
    stream.profile_intervals=[]
    def measured(row):
        started=time.perf_counter()
        try:return original(row)
        finally:stream.profile_intervals.append(dict(kind='stream',file=stream.path.name,start=started,end=time.perf_counter()))
    stream.write=measured
    return stream


def union_seconds(intervals):
    ordered=[]
    for value in intervals:
        a,b=value['start'],value['end']
        if not all(isinstance(x,(int,float)) and math.isfinite(x) for x in (a,b)) or b<a:
            raise ValueError('invalid clock interval')
        ordered.append((a,b))
    total=0.;end=None
    for a,b in sorted(ordered):
        if end is None or a>end:total+=b-a;end=b
        elif b>end:total+=b-end;end=b
    return total
