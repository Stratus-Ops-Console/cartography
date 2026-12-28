from unittest.mock import MagicMock

from cartography.intel.aws.bedrock import agentcore
from tests.data.aws.bedrock.agentcore import AGENT_RUNTIME_ARN
from tests.data.aws.bedrock.agentcore import GATEWAY_ARN
from tests.data.aws.bedrock.agentcore import GATEWAYS
from tests.data.aws.bedrock.agentcore import LAMBDA_ARN
from tests.data.aws.bedrock.agentcore import MCP_RUNTIME_ARN
from tests.data.aws.bedrock.agentcore import REGION
from tests.data.aws.bedrock.agentcore import RUNTIMES


def test_get_gateways_nests_targets() -> None:
    session = MagicMock()
    client = session.client.return_value
    pages = {
        "list_gateways": [{"items": [{"gatewayId": "g-1"}]}, {"items": []}],
        "list_gateway_targets": [{"items": [{"targetId": "t-1"}]}],
    }
    client.get_paginator.side_effect = lambda op: MagicMock(
        paginate=MagicMock(return_value=pages[op])
    )
    client.get_gateway.return_value = {"gatewayArn": "arn", "gatewayId": "g-1"}
    client.get_gateway_target.return_value = {"targetId": "t-1", "name": "x"}

    assert agentcore.get_gateways(session, REGION) == [
        {
            "gatewayArn": "arn",
            "gatewayId": "g-1",
            "targets": [{"targetId": "t-1", "name": "x"}],
        }
    ]
    client.get_gateway_target.assert_called_once_with(
        gatewayIdentifier="g-1", targetId="t-1"
    )


def test_transform_gateway_targets() -> None:
    data = agentcore.transform_gateway_targets(GATEWAYS, REGION)

    assert [t["type"] for t in data] == [
        "lambda",
        "mcp_server",
        "mcp_server",
        "openapi",
    ]
    assert data[0]["lambda_arn"] == LAMBDA_ARN
    assert data[0]["tool_names"] == ["find_booking", "cancel_booking"]
    assert data[0]["credential_provider_types"] == ["GATEWAY_IAM_ROLE"]
    assert data[1]["runtime_arn"] == MCP_RUNTIME_ARN
    assert data[2]["runtime_arn"] is None
    assert data[2]["endpoint"] == "https://mcp.example.com/weather"
    # Only an API definition says what a tool does.
    assert [(t["read_tools"], t["write_tools"]) for t in data[:3]] == [([], [])] * 3
    assert data[3]["read_tools"] == ["listOrders"]
    assert data[3]["write_tools"] == ["DELETE /orders/{id}", "createOrder"]
    assert data[3]["tool_names"] == ["DELETE /orders/{id}", "createOrder", "listOrders"]


def test_runtimes_link_to_their_tools_without_keeping_the_environment() -> None:
    gateways = agentcore.transform_gateways(GATEWAYS, REGION)
    runtimes = agentcore.transform_agent_runtimes(RUNTIMES, REGION)
    agentcore.link_runtimes_to_tools(runtimes, RUNTIMES, gateways)

    links = {r["agentRuntimeArn"]: r["gateway_arns"] for r in runtimes}
    assert links == {AGENT_RUNTIME_ARN: [GATEWAY_ARN], MCP_RUNTIME_ARN: []}
    called = {r["agentRuntimeArn"]: r["called_runtime_arns"] for r in runtimes}
    assert called == {AGENT_RUNTIME_ARN: [MCP_RUNTIME_ARN], MCP_RUNTIME_ARN: []}
    assert "SECRET" not in str(runtimes)
