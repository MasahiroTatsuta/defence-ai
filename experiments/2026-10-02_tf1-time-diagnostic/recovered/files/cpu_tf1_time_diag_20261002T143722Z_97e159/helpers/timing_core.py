"""Nested wall/CPU accounting. No simulator, RNG, or policy dependencies."""
from contextlib import contextmanager
import time


class Timings:
    def __init__(self,wall=time.perf_counter,cpu=time.process_time):
        self.wall=wall;self.cpu=cpu;self.stack=[];self.totals={}

    @contextmanager
    def section(self,name):
        entry=dict(name=name,wall=self.wall(),cpu=self.cpu(),child_wall=0.,child_cpu=0.)
        self.stack.append(entry)
        try:
            yield
        finally:
            wall=self.wall()-entry['wall'];cpu=self.cpu()-entry['cpu']
            assert self.stack.pop() is entry
            item=self.totals.setdefault(name,dict(calls=0,wall_seconds=0.,cpu_seconds=0.,
                exclusive_wall_seconds=0.,exclusive_cpu_seconds=0.,max_wall_seconds=0.))
            item['calls']+=1;item['wall_seconds']+=wall;item['cpu_seconds']+=cpu
            item['exclusive_wall_seconds']+=max(0.,wall-entry['child_wall'])
            item['exclusive_cpu_seconds']+=max(0.,cpu-entry['child_cpu'])
            item['max_wall_seconds']=max(item['max_wall_seconds'],wall)
            if self.stack:
                self.stack[-1]['child_wall']+=wall;self.stack[-1]['child_cpu']+=cpu

    def wrap(self,name,fn):
        def measured(*args,**kwargs):
            with self.section(name):return fn(*args,**kwargs)
        return measured

    def snapshot(self):
        # Only finished spans are accounted; active spans are explicitly listed.
        return dict(sections={n:dict(v) for n,v in self.totals.items()},
            active_sections=[v['name'] for v in self.stack])
