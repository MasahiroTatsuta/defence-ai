"""既存の標的選択を保ち、正のtargetのshotThresholdだけ行動表上限index 5へ。"""
import copy
import operator


def apply_threshold(action):
    if not isinstance(action,(tuple,list)) or len(action)!=1:raise ValueError('single-parent action required')
    target=operator.index(action[0]['target']);threshold=operator.index(action[0]['shotThreshold'])
    if not 0<=target<=5 or not 0<=threshold<=5:raise ValueError('unexpected action index')
    result=copy.deepcopy(action)
    if target==0:return result,'no_target'
    result[0]['shotThreshold']=5
    return result,'shot_threshold_max'
