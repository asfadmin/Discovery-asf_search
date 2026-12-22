import datetime
from collections.abc import Sequence
from copy import copy
from typing import Literal

from asf_search import INTERNAL
from asf_search.ASFSearchOptions import ASFSearchOptions
from asf_search.ASFSession import ASFSession
from asf_search.CMR import translate_opts
from asf_search.CMR.subquery import build_subqueries
from asf_search.search.search_generator import get_page, preprocess_opts


def search_count(
    absoluteOrbit: int | tuple[int, int] | range | Sequence[int | tuple[int, int] | range] = None,
    asfFrame: int | tuple[int, int] | range | Sequence[int | tuple[int, int] | range] = None,
    beamMode: str | Sequence[str] = None,
    beamSwath: str | Sequence[str] = None,
    campaign: str | Sequence[str] = None,
    dataMaturity: Literal['BETA', 'PROVISIONAL', 'VALIDATED'] | Sequence[Literal['BETA', 'PROVISIONAL', 'VALIDATED']] = None,
    maxDoppler: float = None,
    minDoppler: float = None,
    end: datetime.datetime | str = None,
    maxFaradayRotation: float = None,
    minFaradayRotation: float = None,
    flightDirection: str = None,
    flightLine: str = None,
    frame: int | tuple[int, int] | range | Sequence[int | tuple[int, int] | range] = None,
    granule_list: str | Sequence[str] = None,
    groupID: str | Sequence[str] = None,
    insarStackId: str = None,
    instrument: str | Sequence[str] = None,
    intersectsWith: str = None,
    lookDirection: str | Sequence[str] = None,
    offNadirAngle: float | tuple[float, float] | Sequence[float | tuple[float, float]] = None,
    platform: str | Sequence[str] = None,
    polarization: str | Sequence[str] = None,
    processingDate: datetime.datetime | str = None,
    processingLevel: str | Sequence[str] = None,
    product_list: str | Sequence[str] = None,
    relativeOrbit: int | tuple[int, int] | range | Sequence[int | tuple[int, int] | range] = None,
    season: tuple[int, int] = None,
    start: datetime.datetime | str = None,
    ariaVersion: str = None,
    absoluteBurstID: int | Sequence[int] = None,
    relativeBurstID: int | Sequence[int] = None,
    fullBurstID: str | Sequence[str] = None,
    temporalBaselineDays: str | Sequence[str] = None,
    operaBurstID: str | Sequence[str] = None,
    frameCoverage: Literal['FULL', 'PARTIAL'] = None,
    mainBandPolarization: str | Sequence[str] = None,
    sideBandPolarization: str | Sequence[str] = None,
    rangeBandwidth: str | Sequence[str] = None,
    productionConfiguration: Literal['PR', 'UR'] | Sequence[Literal['PR', 'UR']] = None,
    jointObservation: bool = None,
    dataset: str | Sequence[str] = None,
    collections: str | Sequence[str] = None,
    shortName: str | Sequence[str] = None,
    cmr_keywords: tuple[str, str] | Sequence[tuple[str, str]] = None,
    tileID: str | Sequence[str] = None,
    maxResults: int = None,
    session: ASFSession = None,
    opts: ASFSearchOptions = None,
) -> int:
    # Create a kwargs dict, that's all of the 'not None' items, and merge it with opts:
    kwargs = locals()
    opts = ASFSearchOptions() if kwargs['opts'] is None else copy(opts)
    del kwargs['opts']

    kwargs = dict((k, v) for k, v in kwargs.items() if v is not None)
    kw_opts = ASFSearchOptions(**kwargs)

    # Anything passed in as kwargs has priority over anything in opts:
    opts.merge_args(**dict(kw_opts))

    preprocess_opts(opts)

    url = '/'.join(s.strip('/') for s in [f'https://{opts.host}', f'{INTERNAL.CMR_GRANULE_PATH}'])

    count = 0
    for query in build_subqueries(opts):
        translated_opts = translate_opts(query)
        idx = translated_opts.index(('page_size', INTERNAL.CMR_PAGE_SIZE))
        translated_opts[idx] = ('page_size', 0)

        response = get_page(session=opts.session, url=url, translated_opts=translated_opts)
        count += response.json()['hits']
    return count
