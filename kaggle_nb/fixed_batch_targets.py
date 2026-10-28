"""元compute_lossのcritic/actor/priority target呼出しを設定から識別。"""

def target_roles(args):
    roles=[('critic_value',args['value_target']),('critic_return',args['value_target'])]
    if args['policy_target']!=args['value_target']:
        roles += [('actor_value',args['policy_target']),('actor_return',args['policy_target'])]
        actor=(2,3)
    else:actor=(0,1)
    priority=args.get('replay_buffer_config',{}).get('priority_target','TD')
    if priority!='SAME':roles += [('priority_value',priority),('priority_return',priority)]
    return dict(roles=roles,actor_value_index=actor[0],actor_return_index=actor[1],
                return_indices=[i for i,(name,_) in enumerate(roles) if name.endswith('_return')])


def validate_trace(trace,args,modes=None):
    plan=target_roles(args)
    if len(trace)!=len(plan['roles']):raise ValueError('target call count differs from actual configuration')
    if modes is not None and list(modes)!=[mode for _,mode in plan['roles']]:
        raise ValueError('target modes differ from actual configuration')
    return plan
