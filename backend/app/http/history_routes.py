import re
from fastapi import APIRouter, HTTPException
from ..validation.history import history
from ..lattices.results import complete

router = APIRouter(prefix='/api/datasets')


@router.get('/{identifier}/history')
def dataset_history(identifier: str):
    from . import routes
    try:
        validation = history(routes.store, identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail='找不到這份資料集。') from error
    versions = sorted(p.stem for p in (routes.store.directory / 'versions' / identifier).glob('*.ttl')
                      if re.fullmatch(r'[a-f0-9]{64}', p.stem))
    return {**validation, 'versions': versions, 'results': complete(routes.store, identifier)}


@router.get('/{identifier}/versions/{version}')
def dataset_version(identifier: str, version: str):
    from . import routes
    try:
        data = routes.store.read_snapshot(identifier, version).decode('utf-8')
        return {'version': version, 'turtle': data}
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except OSError as error:
        raise HTTPException(status_code=404, detail='找不到這個資料版本。') from error
