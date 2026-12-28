from unittest.mock import MagicMock
from unittest.mock import patch

from cartography.intel.aws import permission_relationships
from cartography.intel.aws.bedrock import agentcore
from tests.data.aws.bedrock.agentcore import ACCOUNT_ID
from tests.data.aws.bedrock.agentcore import AGENT_ROLE_ARN
from tests.data.aws.bedrock.agentcore import AGENT_RUNTIME_ARN
from tests.data.aws.bedrock.agentcore import GATEWAY_ARN
from tests.data.aws.bedrock.agentcore import GATEWAY_ROLE_ARN
from tests.data.aws.bedrock.agentcore import GATEWAYS
from tests.data.aws.bedrock.agentcore import LAMBDA_ARN
from tests.data.aws.bedrock.agentcore import MCP_RUNTIME_ARN
from tests.data.aws.bedrock.agentcore import REGION
from tests.data.aws.bedrock.agentcore import RUNTIMES
from tests.integration.cartography.intel.aws.common import create_test_account
from tests.integration.util import check_nodes
from tests.integration.util import check_rels

UPDATE_TAG = 123456789


def _sync(neo4j_session, update_tag):
    agentcore.sync(
        neo4j_session,
        MagicMock(),
        [REGION],
        ACCOUNT_ID,
        update_tag,
        {"UPDATE_TAG": update_tag, "AWS_ID": ACCOUNT_ID},
    )


@patch.object(agentcore, "get_agent_runtimes")
@patch.object(agentcore, "get_gateways")
def test_sync_agentcore(mock_gateways, mock_runtimes, neo4j_session):
    # Arrange
    mock_gateways.return_value = GATEWAYS
    mock_runtimes.return_value = RUNTIMES
    create_test_account(neo4j_session, ACCOUNT_ID, UPDATE_TAG)
    neo4j_session.run(
        "MERGE (:AWSLambda{id: $fn, arn: $fn}) "
        "MERGE (:AWSRole{id: $r1, arn: $r1}) MERGE (:AWSRole{id: $r2, arn: $r2})",
        fn=LAMBDA_ARN,
        r1=GATEWAY_ROLE_ARN,
        r2=AGENT_ROLE_ARN,
    )

    # Act
    _sync(neo4j_session, UPDATE_TAG)

    # Assert
    gateway, target, runtime = (
        "AWSBedrockAgentCoreGateway",
        "AWSBedrockAgentCoreGatewayTarget",
        "AWSBedrockAgentCoreRuntime",
    )
    assert check_nodes(neo4j_session, gateway, ["id", "name", "authorizer_type"]) == {
        (GATEWAY_ARN, "booking-tools", "CUSTOM_JWT"),
    }
    assert check_nodes(neo4j_session, target, ["name", "type"]) == {
        ("bookings", "lambda"),
        ("pricing", "mcp_server"),
        ("weather", "mcp_server"),
        ("orders", "openapi"),
    }
    assert check_nodes(
        neo4j_session, runtime, ["name", "server_protocol", "authorizer_type"]
    ) == {
        ("concierge", "HTTP", "AWS_IAM"),
        ("pricing_mcp", "MCP", "CUSTOM_JWT"),
    }

    def rels(src, rel, dst, src_key="id", dst_key="id"):
        return check_rels(
            neo4j_session, src, src_key, dst, dst_key, rel, rel_direction_right=True
        )

    assert rels("AWSAccount", "RESOURCE", gateway) == {(ACCOUNT_ID, GATEWAY_ARN)}
    assert rels(gateway, "HAS_ROLE", "AWSRole") == {(GATEWAY_ARN, GATEWAY_ROLE_ARN)}
    assert rels(gateway, "HAS_TARGET", target, dst_key="name") == {
        (GATEWAY_ARN, "bookings"),
        (GATEWAY_ARN, "pricing"),
        (GATEWAY_ARN, "weather"),
        (GATEWAY_ARN, "orders"),
    }
    assert rels(target, "INVOKES", "AWSLambda", src_key="name") == {
        ("bookings", LAMBDA_ARN),
    }
    assert rels(target, "INVOKES", runtime, src_key="name") == {
        ("pricing", MCP_RUNTIME_ARN),
    }
    assert rels(runtime, "USES_GATEWAY", gateway) == {(AGENT_RUNTIME_ARN, GATEWAY_ARN)}
    assert rels(runtime, "USES_RUNTIME", runtime) == {
        (AGENT_RUNTIME_ARN, MCP_RUNTIME_ARN),
    }
    assert rels(runtime, "HAS_ROLE", "AWSRole") == {
        (AGENT_RUNTIME_ARN, AGENT_ROLE_ARN),
        (MCP_RUNTIME_ARN, AGENT_ROLE_ARN),
    }

    # The agent's role may call the gateway; the gateway's own role may not.
    neo4j_session.run(
        "MATCH (a:AWSAccount{id: $acct}), (agent:AWSRole{arn: $agent}), "
        "(other:AWSRole{arn: $other}) SET agent:AWSPrincipal, other:AWSPrincipal "
        "MERGE (a)-[:RESOURCE]->(agent) MERGE (a)-[:RESOURCE]->(other) "
        "MERGE (agent)-[:POLICY]->(p:AWSPolicy{id: 'p1'}) "
        "MERGE (p)-[:STATEMENT]->(s:AWSPolicyStatement{id: 's1'}) "
        "SET s.effect = 'Allow', s.action = ['bedrock-agentcore:InvokeGateway'], "
        "s.resource = [$gateway] "
        "MERGE (other)-[:POLICY]->(q:AWSPolicy{id: 'p2'}) "
        "MERGE (q)-[:STATEMENT]->(t:AWSPolicyStatement{id: 's2'}) "
        "SET t.effect = 'Allow', t.action = ['bedrock-agentcore:Get*'], "
        "t.resource = ['*']",
        acct=ACCOUNT_ID,
        agent=AGENT_ROLE_ARN,
        other=GATEWAY_ROLE_ARN,
        gateway=GATEWAY_ARN,
    )
    permission_relationships.sync(
        neo4j_session,
        MagicMock(),
        [REGION],
        ACCOUNT_ID,
        UPDATE_TAG,
        {
            "permission_relationships_file": "cartography/data/permission_relationships.yaml"
        },
    )
    assert rels("AWSRole", "CAN_INVOKE", gateway, src_key="arn") == {
        (AGENT_ROLE_ARN, GATEWAY_ARN),
    }
    assert rels("AWSRole", "CAN_INVOKE", runtime, src_key="arn") == set()

    # Environment values and URL keys are not in the graph.
    stored = neo4j_session.run("MATCH (n) RETURN properties(n) AS p").value("p")
    assert stored
    assert "SECRET" not in str(stored)

    # Everything goes when it is gone from AWS.
    mock_gateways.return_value = []
    mock_runtimes.return_value = []
    _sync(neo4j_session, UPDATE_TAG + 1)
    for label in (gateway, target, runtime):
        assert check_nodes(neo4j_session, label, ["id"]) == set()
