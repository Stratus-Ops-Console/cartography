from dataclasses import dataclass

from cartography.models.core.common import PropertyRef
from cartography.models.core.nodes import CartographyNodeProperties
from cartography.models.core.nodes import CartographyNodeSchema
from cartography.models.core.relationships import CartographyRelProperties
from cartography.models.core.relationships import CartographyRelSchema
from cartography.models.core.relationships import LinkDirection
from cartography.models.core.relationships import make_target_node_matcher
from cartography.models.core.relationships import OtherRelationships
from cartography.models.core.relationships import TargetNodeMatcher


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetNodeProperties(CartographyNodeProperties):
    id: PropertyRef = PropertyRef(
        "id",
        description="The gateway's ARN plus /target/ and the target's id.",
    )
    target_id: PropertyRef = PropertyRef(
        "targetId",
        extra_index=True,
        description="The identifier of the target, unique within its gateway.",
    )
    name: PropertyRef = PropertyRef(
        "name",
        description="The name of the target. It prefixes the names of its tools.",
    )
    description: PropertyRef = PropertyRef(
        "description",
        description="The description of the target.",
    )
    status: PropertyRef = PropertyRef(
        "status",
        description="The current status of the target.",
    )
    type: PropertyRef = PropertyRef(
        "type",
        description="What the target is: lambda, mcp_server, openapi or smithy.",
    )
    endpoint: PropertyRef = PropertyRef(
        "endpoint",
        description="The MCP server's address, without query string or userinfo.",
    )
    tool_names: PropertyRef = PropertyRef(
        "tool_names",
        description="Names of the tools a target declares inline.",
    )
    read_tools: PropertyRef = PropertyRef(
        "read_tools",
        description=(
            "Tools that only read, for a target made from an inline OpenAPI or "
            "Smithy definition."
        ),
    )
    write_tools: PropertyRef = PropertyRef(
        "write_tools",
        description=(
            "Tools that can change data, for a target made from an inline OpenAPI "
            "or Smithy definition. Empty for a Lambda or MCP server target, whose "
            "tools AWS does not classify."
        ),
    )
    credential_provider_types: PropertyRef = PropertyRef(
        "credential_provider_types",
        description="How the gateway authenticates to the target: GATEWAY_IAM_ROLE, OAUTH or API_KEY.",
    )
    region: PropertyRef = PropertyRef(
        "Region",
        description="The AWS region of the target.",
    )
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToAWSAccountRelProperties(
    CartographyRelProperties
):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToAWSAccountRel(CartographyRelSchema):
    """An AWS account contains the gateway target as a resource."""

    target_node_label: str = "AWSAccount"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("AWS_ID", set_in_kwargs=True)},
    )
    direction: LinkDirection = LinkDirection.INWARD
    rel_label: str = "RESOURCE"
    properties: AWSBedrockAgentCoreGatewayTargetToAWSAccountRelProperties = (
        AWSBedrockAgentCoreGatewayTargetToAWSAccountRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToGatewayRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToGatewayRel(CartographyRelSchema):
    """The gateway exposes the target's tools."""

    target_node_label: str = "AWSBedrockAgentCoreGateway"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("gatewayArn")},
    )
    direction: LinkDirection = LinkDirection.INWARD
    rel_label: str = "HAS_TARGET"
    properties: AWSBedrockAgentCoreGatewayTargetToGatewayRelProperties = (
        AWSBedrockAgentCoreGatewayTargetToGatewayRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToAWSLambdaRelProperties(
    CartographyRelProperties
):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToAWSLambdaRel(CartographyRelSchema):
    """The target runs the Lambda function."""

    target_node_label: str = "AWSLambda"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"arn": PropertyRef("lambda_arn")},
    )
    direction: LinkDirection = LinkDirection.OUTWARD
    rel_label: str = "INVOKES"
    properties: AWSBedrockAgentCoreGatewayTargetToAWSLambdaRelProperties = (
        AWSBedrockAgentCoreGatewayTargetToAWSLambdaRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToRuntimeRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetToRuntimeRel(CartographyRelSchema):
    """The target is an MCP server hosted on AgentCore Runtime."""

    target_node_label: str = "AWSBedrockAgentCoreRuntime"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("runtime_arn")},
    )
    direction: LinkDirection = LinkDirection.OUTWARD
    rel_label: str = "INVOKES"
    properties: AWSBedrockAgentCoreGatewayTargetToRuntimeRelProperties = (
        AWSBedrockAgentCoreGatewayTargetToRuntimeRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayTargetSchema(CartographyNodeSchema):
    """
    One target behind an Amazon Bedrock AgentCore Gateway: a Lambda function, an
    MCP server, or an API described by an OpenAPI or Smithy model.
    """

    label: str = "AWSBedrockAgentCoreGatewayTarget"
    properties: AWSBedrockAgentCoreGatewayTargetNodeProperties = (
        AWSBedrockAgentCoreGatewayTargetNodeProperties()
    )
    sub_resource_relationship: AWSBedrockAgentCoreGatewayTargetToAWSAccountRel = (
        AWSBedrockAgentCoreGatewayTargetToAWSAccountRel()
    )
    other_relationships: OtherRelationships = OtherRelationships(
        [
            AWSBedrockAgentCoreGatewayTargetToGatewayRel(),
            AWSBedrockAgentCoreGatewayTargetToAWSLambdaRel(),
            AWSBedrockAgentCoreGatewayTargetToRuntimeRel(),
        ],
    )
