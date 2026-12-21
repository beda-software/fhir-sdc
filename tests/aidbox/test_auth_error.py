from types import SimpleNamespace

import pytest
from fhirpy.base.exceptions import AuthorizationError, ForbiddenError, OperationOutcome

from app.aidbox.utils import prepare_args


async def run_failing_operation(error):
    @prepare_args
    async def operation(_request):
        raise error

    return await operation(
        {"request": ["POST", "fhir", "Questionnaire", "$populate"]},
        {
            "app": {
                "client": SimpleNamespace(
                    url="http://aidbox", authorization=None, extra_headers={}
                ),
                "settings": SimpleNamespace(JUTE_SERVICE="", FHIRPATH_MAPPING_SERVICE=""),
            },
            "headers": {"Authorization": "Bearer expired"},
            "route-params": {},
        },
    )


async def test_unauthorized_keeps_the_upstream_body():
    body = '{"resourceType":"OperationOutcome","id":"security"}'
    response = await run_failing_operation(AuthorizationError(body))
    assert response.status == 401
    assert response.text == body
    assert response.content_type == "text/plain"


@pytest.mark.parametrize("error", [ForbiddenError("Denied"), OperationOutcome("Invalid")])
async def test_other_errors_reach_the_sdk(error):
    with pytest.raises(type(error)) as caught:
        await run_failing_operation(error)
    assert caught.value is error
