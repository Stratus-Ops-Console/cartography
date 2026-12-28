import json

import pytest

from cartography.intel.common.tool_operations import split_openapi_operations
from cartography.intel.common.tool_operations import split_smithy_operations


@pytest.mark.parametrize(
    "definition",
    [None, "", "not: [closed", "just text", [], {"paths": None}, {"paths": {"/a": 1}}],
)
def test_unusable_definitions_say_nothing(definition):
    assert split_openapi_operations(definition) == ([], [])
    assert split_smithy_operations(definition) == ([], [])


def test_smithy_operations() -> None:
    def operation(**traits):
        return {
            "type": "operation",
            "traits": {f"smithy.api#{k}": v for k, v in traits.items()},
        }

    model = {
        "smithy": "2.0",
        "shapes": {
            "com.example#Orders": {"type": "service"},
            "com.example#GetOrder": operation(readonly={}),
            "com.example#ListOrders": operation(http={"method": "GET", "uri": "/"}),
            "com.example#CancelOrder": operation(http={"method": "POST", "uri": "/"}),
            "com.example#Bare": {"type": "operation"},
        },
    }

    assert split_smithy_operations(json.dumps(model)) == (
        ["GetOrder", "ListOrders"],
        ["Bare", "CancelOrder"],
    )
