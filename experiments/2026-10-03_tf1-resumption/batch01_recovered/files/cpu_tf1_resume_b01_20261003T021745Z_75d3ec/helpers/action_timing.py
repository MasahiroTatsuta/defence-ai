"""3秒制限を維持し、タイムアウトを代替乱数行動へ変換せず診断失敗として残す。"""
import time
import traceback


class ActionTiming:
    def __init__(self, original_action, timeout_error):
        self.original_action=original_action
        self.timeout_error=timeout_error
        self.wall={'Red':[],'Blue':[]}
        self.cpu={'Red':[],'Blue':[]}
        self.failures=[]

    def __call__(self,args,time_out):
        team=args[-1]
        started=time.perf_counter();cpu_started=time.process_time()
        try:
            return self.original_action(args,time_out)
        except Exception as exc:
            self.failures.append(dict(team=team,team_call=len(self.wall[team])+1,
                time_limit_seconds=time_out,exception_type=type(exc).__name__,
                timeout=isinstance(exc,self.timeout_error),traceback=traceback.format_exc()))
            if isinstance(exc,self.timeout_error):
                # fight.step_fowardがTimeoutErrorを握り潰しspace.sample()へ進むのを防ぐ。
                # RuntimeErrorはFight.runで無効試合となる。成功や敗北の得点にしない。
                raise RuntimeError(f'{team} action exceeded {time_out} seconds; original traceback saved in metrics.json') from exc
            raise
        finally:
            self.wall[team].append(time.perf_counter()-started)
            self.cpu[team].append(time.process_time()-cpu_started)
