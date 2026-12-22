import datetime
import time
from collections.abc import Sequence
from copy import copy
from typing import Literal

from asf_search import ASF_LOGGER, ASFSearchResults
from asf_search.ASFSearchOptions import ASFSearchOptions
from asf_search.ASFSession import ASFSession
from asf_search.search.search_generator import search_generator


def search(
    absoluteOrbit: int | tuple[int, int] | range | Sequence[int | tuple[int, int] | range] = None,
    asfFrame: int | tuple[int, int] | range | Sequence[int | tuple[int, int] | range] = None,
    beamMode: str | Sequence[str] = None,
    beamSwath: str | Sequence[str] = None,
    campaign: str | Sequence[str] = None,
    siteDescription: str | Sequence[str] = None,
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
    jointObservation: bool = None,
    productionConfiguration: Literal['PR', 'UR'] | Sequence[Literal['PR', 'UR']] = None,
    dataset: str | Sequence[str] = None,
    collections: str | Sequence[str] = None,
    shortName: str | Sequence[str] = None,
    cmr_keywords: tuple[str, str] | Sequence[tuple[str, str]] = None,
    maxResults: int = None,
    tileID: str | Sequence[str] = None,
    session: ASFSession = None,
    opts: ASFSearchOptions = None,
) -> ASFSearchResults:
    """
    Performs a generic search against the Central Metadata Repository (CMR),
    returning all results in a single list.
    (For accessing results page by page see `asf_search.search_generator()`)

    Accepts a number of search parameters, and/or an ASFSearchOptions object.
    If an ASFSearchOptions object is provided as well as other specific parameters,
    the two sets of options will be merged, preferring the specific keyword arguments.

    Parameters
    ----------
    absoluteOrbit:
        For ALOS, ERS-1, ERS-2, JERS-1, and RADARSAT-1, Sentinel-1A, Sentinel-1B
        this value corresponds to the orbit count within the orbit cycle.
        For UAVSAR it is the Flight ID.
    ariaVersion:
        For ARIAS1GUNW this value describes the version a product was generated under
    asfFrame:
        This is primarily an ASF / JAXA frame reference. However,
        some platforms use other conventions. See ‘frame’ for ESA-centric frame searches.
    beamMode:
        The beam mode used to acquire the data.
    beamSwath:
        Encompasses a look angle and beam mode.
    campaign:
        For UAVSAR and AIRSAR data collections only. Search by general location,
        site description, or data grouping as supplied by flight agency or project.
    dataMaturity:
        For NISAR data collections only. Determined by when products were processed
    maxDoppler:
        Doppler provides an indication of how much the look direction deviates
        from the ideal perpendicular flight direction acquisition.
    minDoppler:
        Doppler provides an indication of how much the look direction deviates
        from the ideal perpendicular flight direction acquisition.
    end:
        End date of data acquisition. Supports timestamps
        as well as natural language such as "3 weeks ago"
    maxFaradayRotation:
        Rotation of the polarization plane of
        the radar signal impacts imagery, as HH and HV signals become mixed.
    minFaradayRotation:
        Rotation of the polarization plane of
        the radar signal impacts imagery, as HH and HV signals become mixed.
    flightDirection:
        Satellite orbit direction during data acquisition
    flightLine:
        Specify a flightline for UAVSAR or AIRSAR.
    frame:
        ESA-referenced frames are offered to give users a universal framing convention.
        Each ESA frame has a corresponding ASF frame assigned. See also: asfframe
    granule_list:
        List of specific granules.
        Search results may include several products per granule name.
        Supports wildcard queries (*/?)
    groupID:
        Identifier used to find products considered to
        be of the same scene but having different granule names
    insarStackId:
        Identifier used to find products of the same InSAR stack
    instrument:
        The instrument used to acquire the data. See also: platform
    intersectsWith:
        Search by polygon, linestring,
        or point defined in 2D Well-Known Text (WKT)
    lookDirection:
        Left or right look direction during data acquisition
    offNadirAngle:
        Off-nadir angles for ALOS PALSAR
    platform:
        Remote sensing platform that acquired the data.
        Platforms that work together, such as Sentinel-1A/1B and ERS-1/2
        have multi-platform aliases available. See also: instrument
    polarization:
        A property of SAR electromagnetic waves
        that can be used to extract meaningful information about surface properties of the earth.
    processingDate:
        Used to find data that has been processed at ASF since a given
        time and date. Supports timestamps as well as natural language such as "3 weeks ago"
    processingLevel:
        Level to which the data has been processed
    product_list:
        List of specific products.
        Guaranteed to be at most one product per product name.
    relativeOrbit:
        Path or track of satellite during data acquisition.
        For UAVSAR it is the Line ID.
    season:
        Start and end day of year for desired seasonal range.
        This option is used in conjunction with start/end to specify a seasonal range
        within an overall date range.
    start:
        Start date of data acquisition.
        Supports timestamps as well as natural language such as "3 weeks ago"
    collections:
        List of collections (concept-ids) to limit search to
    temporalBaselineDays:
        List of temporal baselines,
        used for Sentinel-1 Interferogram (BETA)
    tileID:
        For DIST-ALERT-S1 product type products
    maxResults:
        The maximum number of results to be returned by the search
    session:
        An ASFSession (or other requests.Session subclass) used to query CMR,
        such as an authenticated session. Takes priority over `opts.session`
    opts:
        An ASFSearchOptions object describing the search parameters to be used.
        Search parameters specified outside this object will override in event of a conflict.

    Returns
    -------
    `asf_search.ASFSearchResults` (list of search results of subclass ASFProduct)
    """
    kwargs = locals()
    data = dict((k, v) for k, v in kwargs.items() if k not in ['host', 'opts'] and v is not None)

    opts = ASFSearchOptions() if opts is None else copy(opts)
    opts.merge_args(**data)

    results = ASFSearchResults([])

    # The last page will be marked as complete if results sucessful
    perf = time.time()
    for page in search_generator(opts=opts):
        ASF_LOGGER.debug(f'Page Time Elapsed {time.time() - perf}')
        results.extend(page)
        results.searchComplete = page.searchComplete
        results.searchOptions = page.searchOptions
        perf = time.time()

    if not results.searchComplete:
        msg = (
            'Results may be incomplete due to a search error. '
            'See ASF_LOGGER logging for more details.'
        )

        ASF_LOGGER.error(msg)

    try:
        results.sort(key=lambda p: p.get_sort_keys(), reverse=True)
    except TypeError as exc:
        ASF_LOGGER.warning(f'Failed to sort final results, leaving results unsorted. Reason: {exc}')

    return results
