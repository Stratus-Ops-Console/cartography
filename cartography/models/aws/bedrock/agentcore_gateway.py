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
class AWSBedrockAgentCoreGatewayNodeProperties(CartographyNodeProperties):
    id: PropertyRef = PropertyRef(
        "gatewayArn",
        description="The ARN of the gateway.",
    )
    arn: PropertyRef = PropertyRef(
        "gatewayArn",
        extra_index=True,
        description="The ARN of the gateway.",
    )
    gateway_id: PropertyRef = PropertyRef(
        "gatewayId",
        extra_index=True,
        description="The unique identifier of the gateway.",
    )
    name: PropertyRef = PropertyRef(
        "name",
        description="The name of the gateway.",
    )
    description: PropertyRef = PropertyRef(
        "description",
        description="The description of the gateway.",
    )
    status: PropertyRef = PropertyRef(
        "status",
        description="The current status of the gateway.",
    )
    url: PropertyRef = PropertyRef(
        "gatewayUrl",
        description="The MCP endpoint agents call.",
    )
    protocol_type: PropertyRef = PropertyRef(
        "protocolType",
        description="The protocol the gateway speaks, such as MCP.",
    )
    authorizer_type: PropertyRef = PropertyRef(
        "authorizerType",
        description="How callers are authorized, such as CUSTOM_JWT or AWS_IAM.",
    )
    role_arn: PropertyRef = PropertyRef(
        "roleArn",
        description="The IAM role the gateway assumes to call its targets.",
    )
    created_at: PropertyRef = PropertyRef(
        "createdAt",
        description="When the gateway was created.",
    )
    updated_at: PropertyRef = PropertyRef(
        "updatedAt",
        description="When the gateway was last updated.",
    )
    region: PropertyRef = PropertyRef(
        "Region",
        description="The AWS region of the gateway.",
    )
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayToAWSAccountRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayToAWSAccountRel(CartographyRelSchema):
    """An AWS account contains the gateway as a resource."""

    target_node_label: str = "AWSAccount"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("AWS_ID", set_in_kwargs=True)},
    )
    direction: LinkDirection = LinkDirection.INWARD
    rel_label: str = "RESOURCE"
    properties: AWSBedrockAgentCoreGatewayToAWSAccountRelProperties = (
        AWSBedrockAgentCoreGatewayToAWSAccountRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayToAWSRoleRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewayToAWSRoleRel(CartographyRelSchema):
    """The gateway calls its targets with the IAM role."""

    target_node_label: str = "AWSRole"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"arn": PropertyRef("roleArn")},
    )
    direction: LinkDirection = LinkDirection.OUTWARD
    rel_label: str = "HAS_ROLE"
    properties: AWSBedrockAgentCoreGatewayToAWSRoleRelProperties = (
        AWSBedrockAgentCoreGatewayToAWSRoleRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreGatewaySchema(CartographyNodeSchema):
    """
    An Amazon Bedrock [AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html):
    one MCP endpoint that puts Lambda functions, APIs and MCP servers in front of
    agents as tools.
    """

    label: str = "AWSBedrockAgentCoreGateway"
    properties: AWSBedrockAgentCoreGatewayNodeProperties = (
        AWSBedrockAgentCoreGatewayNodeProperties()
    )
    sub_resource_relationship: AWSBedrockAgentCoreGatewayToAWSAccountRel = (
        AWSBedrockAgentCoreGatewayToAWSAccountRel()
    )
    other_relationships: OtherRelationships = OtherRelationships(
        [
            AWSBedrockAgentCoreGatewayToAWSRoleRel(),
        ],
    )
