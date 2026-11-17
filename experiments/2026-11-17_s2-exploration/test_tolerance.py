"""verify.same_probe_report：Host(macOS)とKaggle(Linux)の誤差見積もりの差は1e-14まで許し、誤差そのものの上限・他項目の完全一致・非有限値は従来どおり拒否する。"""
from verify import same_probe_report
def raises(h,s):
 try:same_probe_report(h,s)
 except AssertionError:return True
 return False
def main():
 base=dict(a=1,max_body_conversion_error=2.220446049250313e-16,max_actual_last_action_error=1e-9)
 assert not raises(dict(base,max_body_conversion_error=1.3912482277333993e-15),base)  # exploration_0の実測差1.17e-15
 assert raises(dict(base,max_body_conversion_error=2e-14),base)
 assert raises(dict(base,max_body_conversion_error=3e-11),dict(base,max_body_conversion_error=3e-11))
 assert raises(dict(base,max_actual_last_action_error=6e-7),dict(base,max_actual_last_action_error=6e-7))
 assert raises(dict(base,a=2),base) and raises(dict(base,b=1),base)
 assert raises(dict(base,max_body_conversion_error=float('nan')),base)
 print('tolerance test passed: 1.17e-15 accepted; 2e-14 gap, limits, other keys, NaN rejected')
if __name__=='__main__':main()
