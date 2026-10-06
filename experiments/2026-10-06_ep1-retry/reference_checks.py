"""Previously audited opaque-UUID label/share checks; original function bodies unchanged."""
from uuid import UUID

def valid_uuid(value):
    assert isinstance(value,str) and str(UUID(value)) == value.lower()
    assert UUID(value).int != 0, 'live shared missile target UUID missing'
    return value

def reference_structure(table):
    """Opaque UUID spelling varies per process; label/share relationships do not."""
    assert set(table)=={'managers','coordinates'}
    managers=table['managers'];coordinates=table['coordinates'];entities={};pairs=set()
    assert len(set(managers.values()))==len(managers)
    assert sorted(managers.values())==[f'CRS_MANAGER_{i:04d}' for i in range(len(managers))]
    for identity in managers:valid_uuid(identity)
    result=[]
    for i,c in enumerate(coordinates):
        assert set(c)=={'manager','entity','label'} and c['manager'] in managers
        valid_uuid(c['entity']);assert c['label']==f'CRS_{i:04d}'
        pair=(c['manager'],c['entity']);assert pair not in pairs; pairs.add(pair)
        entity=entities.setdefault(c['entity'],f'ENTITY_{len(entities):04d}')
        result.append(dict(manager=managers[c['manager']],entity=entity,label=c['label']))
    return dict(managers=sorted(managers.values()),coordinates=result)

def track_structure(table):
    assert table.get('00000000-0000-0000-0000-000000000000')=='NO_TARGET'
    assert len(set(table.values()))==len(table), 'track UUID aliases multiple references'
    for identity,label in table.items():
        assert isinstance(label,str) and label
        if label!='NO_TARGET':valid_uuid(identity)
    return sorted(table.values())
