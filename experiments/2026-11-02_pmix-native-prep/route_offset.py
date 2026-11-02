"""疎通の後半4件を通し番号4..7に束縛。学習更新数は呼出側で検査。"""

def generation_index(pool, issued):
    if not isinstance(pool,dict) or type(issued) is not int or issued<0:
        raise ValueError('invalid issuance')
    offset=pool.get('route_index_offset',0)
    if type(offset) is not int or offset not in (0,4):
        raise ValueError('invalid route offset')
    if offset and (pool.get('mode')!='smoke' or pool.get('arm')!='Pmix' or pool.get('max_issued')!=4):
        raise ValueError('route offset allowed only for Pmix smoke')
    if type(pool.get('max_issued')) is not int or issued>=pool['max_issued']:
        raise ValueError('generation budget exhausted')
    return issued+offset
