"""Preserve the constructor ordering actually used by contextual features."""
import copy

def training_export_config(pristine,training):
    if pristine!=training:raise ValueError('training/inference architecture values differ')
    if set(training.get('critic',{}))!={'value','return'}:raise ValueError('unexpected critic feature keys')
    return copy.deepcopy(training)

def actual_recipe_pristine(pristine,captured):
    order=list(captured['critic'])
    if set(order)!=set(pristine['critic']):raise ValueError('captured critic architecture differs')
    result=copy.deepcopy(pristine)
    result['critic']={k:result['critic'][k] for k in order}
    return result
