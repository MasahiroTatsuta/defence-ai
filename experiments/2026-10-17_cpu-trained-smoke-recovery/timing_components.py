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
