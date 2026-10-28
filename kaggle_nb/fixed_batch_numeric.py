"""固定batch結果の数値検査。負の無限大の例外はpolicy logitsだけ。"""

def inspect_fixed_result(result, inspect_tensors):
    predictions=result.get('predictions')
    if not isinstance(predictions,list) or not predictions:
        raise ValueError('fixed-batch predictions missing')
    issues=[]
    def check(value,prefix,allow=False):
        for issue in inspect_tensors(value,allow_negative_inf=allow):
            issues.append(dict(issue,component=prefix))
    for i,prediction in enumerate(predictions):
        if not isinstance(prediction,dict) or prediction.get('policy') is None:
            raise ValueError('policy prediction missing')
        check(prediction['policy'],f'predictions/{i}/policy',True)
        check({k:v for k,v in prediction.items() if k!='policy'},f'predictions/{i}/other')
    check({k:v for k,v in result.items() if k!='predictions'},'nonpolicy_result')
    return issues
