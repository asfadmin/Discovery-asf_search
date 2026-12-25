from numbers import Number
from asf_search import ASFProduct, ASFSearchOptions
from asf_search import ASFSession
# from asf_search.CMR.translate import get

from tenacity import retry, retry_if_exception_type, stop_after_attempt
from asf_search import ASF_LOGGER
from asf_search.ASFSearchOptions.validator_map import validator_map
from asf_search.CMR.subquery import build_subqueries
from asf_search.CMR.translate import try_parse_date
from asf_search.constants import INTERNAL
from asf_search.exceptions import ASFSearch4xxError, ASFSearch5xxError, ASFSearchError
from asf_search.search import search, granule_search, product_search
from asf_search.ASFSearchResults import ASFSearchResults
from asf_search.CMR import dataset_collections
from pytest import raises, warns
from typing import List
import requests
import requests_mock

from asf_search.search.search_generator import as_ASFProduct, preprocess_opts

SEARCHAPI_URL = "https://api.daac.asf.alaska.edu"
SEARCHAPI_ENDPOINT = "/services/search/param?"


def run_test_ASFSearchResults(search_resp):
    search_results = ASFSearchResults(
        [as_ASFProduct(product, ASFSession()) for product in search_resp]
    )

    assert len(search_results) == len(search_resp)
    assert search_results.geojson()["type"] == "FeatureCollection"

    for idx, feature in enumerate(search_results):
        # temporal and perpendicular baseline values are calculated post-search,
        # so there's no instance where they'll be returned in a CMR search
        search_resp[idx]["properties"].pop("temporalBaseline", None)
        search_resp[idx]["properties"].pop("perpendicularBaseline", None)

        assert feature.geojson()["geometry"] == search_resp[idx]["geometry"]
        for key, item in feature.geojson()["properties"].items():
            if key == "esaFrame":
                assert search_resp[idx]["properties"]["frameNumber"] == item
            elif "esaFrame" in feature.geojson()["properties"].keys() and key == "frameNumber":
                continue
            elif key in ["stopTime", "startTime", "processingDate"]:
                assert try_parse_date(item) == try_parse_date(search_resp[idx]["properties"][key])
            elif search_resp[idx]["properties"].get(key) is not None and item is not None:
                assert item == search_resp[idx]["properties"][key]


def run_test_search(search_parameters, answer):
    with requests_mock.Mocker() as m:
        m.post(
            f"https://{INTERNAL.CMR_HOST}{INTERNAL.CMR_GRANULE_PATH}",
            json={"items": answer, "hits": len(answer)},
        )
        response = search(**search_parameters)

        if search_parameters.get("maxResults", False):
            assert len(response) == search_parameters["maxResults"]

        assert len(response) == len(answer)
        # assert(response.geojson()["features"] == answer)


def run_test_search_with_session(search_parameters, answer):
    session = ASFSession()
    session.headers.update({"X-Test-Session": "search-session"})

    # session in opts, to check the session keyword argument takes priority
    opts_session = ASFSession()
    opts_session.headers.update({"X-Test-Session": "opts-session"})
    opts = ASFSearchOptions(session=opts_session)

    with requests_mock.Mocker() as m:
        m.post(
            f"https://{INTERNAL.CMR_HOST}{INTERNAL.CMR_GRANULE_PATH}",
            json={"items": answer, "hits": len(answer)},
        )

        with warns(UserWarning):
            response = search(session=session, opts=opts, **search_parameters)

        for request in m.request_history:
            assert request.headers.get("X-Test-Session") == "search-session"

        assert len(response) == len(answer)
        assert response.searchOptions.session is session
        assert opts.session is opts_session
        for product in response:
            assert product.session is session

        # granule_search() and product_search() pass the session through to search()
        for response in [
            granule_search(["ALPSRS279162400"], session=session),
            product_search(["ALPSRS279162400"], session=session),
        ]:
            assert response.searchOptions.session is session


def run_test_search_http_error(
    search_parameters, status_code: Number, report: str, body: str = None
):
    if not len(search_parameters.keys()):
        # Gateways in front of CMR can reply with a body that isn't JSON
        content = {"json": {"errors": {"report": report}}} if body is None else {"text": body}
        expected_error = ASFSearch4xxError if status_code < 500 else ASFSearch5xxError
        with requests_mock.Mocker() as m:
            m.register_uri(
                "POST",
                f"https://{INTERNAL.CMR_HOST}{INTERNAL.CMR_GRANULE_PATH}",
                status_code=status_code,
                **content,
            )
            m.register_uri("POST", "https://search-error-report.asf.alaska.edu/", real_http=True)
            searchOptions = ASFSearchOptions(**search_parameters)
            with raises(expected_error, match=report):
                search(opts=searchOptions)
            return

    # If we're not doing an empty search we want to fire off one real query to CMR, then interrupt it with an error
    # We can tell a search isn't the first one by checking if 'CMR-Search-After' has been set
    def custom_matcher(request: requests.Request):
        if "CMR-Search-After" in request.headers.keys():
            resp = requests.Response()
            resp.status_code = 200
            return resp
        return None

    with requests_mock.Mocker() as m:
        m.register_uri(
            "POST",
            f"https://{INTERNAL.CMR_HOST}{INTERNAL.CMR_GRANULE_PATH}",
            real_http=True,
        )
        m.register_uri(
            "POST",
            f"https://{INTERNAL.CMR_HOST}{INTERNAL.CMR_GRANULE_PATH}",
            additional_matcher=custom_matcher,
            status_code=status_code,
            json={"errors": {"report": report}},
        )
        m.register_uri("POST", "https://search-error-report.asf.alaska.edu/", real_http=True)

        search_parameters["maxResults"] = INTERNAL.CMR_PAGE_SIZE + 1
        searchOptions = ASFSearchOptions(**search_parameters)

        with raises(ASFSearchError):
            search(opts=searchOptions)


def run_test_dataset_search(datasets: List):
    if any(dataset for dataset in datasets if dataset_collections.get(dataset) is None):
        with raises(ValueError):
            search(dataset=datasets, maxResults=1)
    else:
        for dataset in datasets:
            valid_short_names = list(dataset_collections.get(dataset))

            response = search(dataset=dataset, maxResults=250)

            # Get collection shortName of all granules
            shortNames = list(
                set(
                    [
                        shortName
                        for product in response
                        if (
                            shortName := ASFProduct.umm_get(
                                product.umm, "CollectionReference", "ShortName"
                            )
                        )
                        is not None
                    ]
                )
            )

            # and check that results are limited to the expected datasets by their shortname
            for shortName in shortNames:
                assert shortName in valid_short_names


def run_test_build_subqueries(params: ASFSearchOptions, expected: List):
    # mainly for getting platform aliases
    preprocess_opts(params)
    actual = build_subqueries(params)
    for a, b in zip(actual, expected):
        for key, actual_val in a:
            expected_val = getattr(b, key)
            if isinstance(actual_val, list):
                if key == "cmr_keywords":
                    for idx, key_value_pair in enumerate(actual_val):
                        assert key_value_pair == expected_val[idx]
                else:
                    if len(actual_val) > 0:  # ASFSearchOptions leaves empty lists as None
                        expected_set = set(expected_val)
                        actual_set = set(actual_val)

                        difference = expected_set.symmetric_difference(actual_set)
                        assert len(difference) == 0, (
                            f'Found {len(difference)} missing entries for subquery generated keyword: "{key}"\n{list(difference)}'
                        )
            else:
                assert actual_val == expected_val


def run_test_keyword_aliasing_results(params: ASFSearchOptions):
    module_response = search(opts=params)

    try:
        api_response = query_endpoint(dict(params))
    except requests.ReadTimeout:
        ASF_LOGGER.warn(f"SearchAPI timed out, skipping test for params {str(params)}")
        return

    api_results = api_response["results"]

    api_set = {product["granuleName"] for product in api_results}
    module_set = {product.properties["sceneName"] for product in module_response}

    difference = api_set.symmetric_difference(module_set)
    assert len(difference) == 0
    # for product in module_response:
    #     sceneName = product.properties["sceneName"]
    #     assert api_dict.get(sceneName, False), (
    #         f"Found unexpected scene in asf-search module results, {sceneName}\{dict(params)}"
    #     )


def _convert_nested_lists_to_ranges(param_value):
    return [
        (param_value[0], param_value[1]) if isinstance(param_value, list) else param_value
        for param_value in param_value
    ]
    pass


def run_test_granule_search_patterns(params: dict, output: dict):
    for param_key, param_value in params.items():
        validator_method = validator_map.get(param_key)
        # Convert any nested lists into ranges since yaml doesn't support ()
        if callable(validator_method) and validator_method.__name__.endswith("_range_list"):
            if isinstance(param_value, list):
                params[param_key] = _convert_nested_lists_to_ranges(param_value)

    opts = ASFSearchOptions(**params)
    response = search(opts=opts)
    if not output["expect_results"]:
        assert len(response) == 0
    else:
        expected_properties: dict = output["expected_properties"]
        for property, value in expected_properties.items():
            if isinstance(value, list):
                expanded_list = []
                for val in value:
                    if isinstance(val, list):
                        expanded_list.extend([*range(val[0], val[1] + 1)])
                    else:
                        expanded_list.append(val)
                expected_properties[property] = expanded_list

        for result in response:
            for property, expected_values in expected_properties.items():
                if isinstance(expected_values, list):
                    if isinstance(result.properties[property], list):
                        assert any(
                            value in expected_values for value in result.properties[property]
                        )
                    else:
                        assert result.properties[property] in expected_values
                else:
                    assert result.properties[property] == expected_values


@retry(
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type(requests.HTTPError),
    reraise=True,
)
def query_endpoint(params):
    response = requests.post(
        url=SEARCHAPI_URL + SEARCHAPI_ENDPOINT, data={**params, "output": "jsonlite"}
    )
    response.raise_for_status()

    return response.json()
