"""Stable same-allocation identity, lossless space schema and exact gate."""
import hashlib
import os
from pathlib import Path
import socket
from ammo_core import tree


def cpu_identity():
    import numpy as np
    import torch
    lines=Path('/proc/cpuinfo').read_text().splitlines()
    def first(key):return next(s.split(':',1)[1].strip() for s in lines if s.startswith(key))
    return dict(hostname=socket.gethostname(),vendor_id=first('vendor_id'),model_name=first('model name'),
        cpu_family=first('cpu family'),cpu_model=first('model\t'),stepping=first('stepping'),flags=first('flags'),
        capability=torch.backends.cpu.get_cpu_capability(),torch_threads=torch.get_num_threads(),
        interop_threads=torch.get_num_interop_threads(),deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
        cpu_affinity=sorted(os.sched_getaffinity(0)),torch_version=torch.__version__,numpy_version=np.__version__,
        torch_config_sha256=hashlib.sha256(torch.__config__.show().encode()).hexdigest())


def space_schema(space):
    kind=type(space).__name__
    if kind=='Dict':return dict(kind=kind,spaces=[[key,space_schema(value)] for key,value in space.spaces.items()])
    if kind=='Tuple':return dict(kind=kind,spaces=[space_schema(value) for value in space.spaces])
    if kind=='Box':return dict(kind=kind,dtype=space.dtype.str,shape=list(space.shape),low=tree(space.low),high=tree(space.high))
    if kind=='Discrete':return dict(kind=kind,n=int(space.n),start=int(space.start))
    raise TypeError('unexpected frozen space kind '+kind)


def diagnostic_gate(rows):
    """Mismatch is a recorded diagnostic result; it never counts as gate success."""
    assert set(rows)=={'success_state','failed_state'}
    repeats,monitor_neutral,original=[],[],[]
    for name,values in rows.items():
        assert set(values)=={'original','repeat','monitored','monitored_repeat'}
        repeats.append(values['original']==values['repeat'] and values['monitored']==values['monitored_repeat'])
        monitor_neutral.append(values['original']==values['monitored'])
        original.extend(value['original_reproduced'] for value in values.values())
    result=dict(identical_input_repeats_equal=all(repeats),additional_monitor_neutral=all(monitor_neutral),
        all_original_states_exactly_reproduced=all(original))
    result['resume_allowed']=all(result.values())
    return result
