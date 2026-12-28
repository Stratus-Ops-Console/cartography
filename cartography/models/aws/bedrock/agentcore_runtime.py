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
class AWSBedrockAgentCoreRuntimeNodeProperties(CartographyNodeProperties):
    id: PropertyRef = PropertyRef(
        "agentRuntimeArn",
        description="The ARN of the runtime.",
    )
    arn: PropertyRef = PropertyRef(
        "agentRuntimeArn",
        extra_index=True,
        description="The ARN of the runtime.",
    )
    runtime_id: PropertyRef = PropertyRef(
        "agentRuntimeId",
        extra_index=True,
        description="The unique identifier of the runtime.",
    )
    name: PropertyRef = PropertyRef(
        "agentRuntimeName",
        description="The name of the runtime.",
    )
    description: PropertyRef = PropertyRef(
        "description",
        description="The description of the runtime.",
    )
    version: PropertyRef = PropertyRef(
        "agentRuntimeVersion",
        description="The latest version of the runtime.",
    )
    status: PropertyRef = PropertyRef(
        "status",
        description="The current status of the runtime.",
    )
    server_protocol: PropertyRef = PropertyRef(
        "server_protocol",
        description="What the runtime serves: HTTP, MCP or A2A. AWS treats an unset value as HTTP.",
    )
    network_mode: PropertyRef = PropertyRef(
        "network_mode",
        description="The network mode: PUBLIC or VPC.",
    )
    authorizer_type: PropertyRef = PropertyRef(
        "authorizer_type",
        description="How callers are authorized: CUSTOM_JWT when a JWT authorizer is configured, otherwise AWS_IAM.",
    )
    container_uri: PropertyRef = PropertyRef(
        "container_uri",
        description="The container image the runtime runs.",
    )
    role_arn: PropertyRef = PropertyRef(
        "roleArn",
        description="The IAM role the runtime runs as.",
    )
    created_at: PropertyRef = PropertyRef(
        "createdAt",
        description="When the runtime was created.",
    )
    updated_at: PropertyRef = PropertyRef(
        "lastUpdatedAt",
        description="When the runtime was last updated.",
    )
    region: PropertyRef = PropertyRef(
        "Region",
        description="The AWS region of the runtime.",
    )
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToAWSAccountRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToAWSAccountRel(CartographyRelSchema):
    """An AWS account contains the runtime as a resource."""

    target_node_label: str = "AWSAccount"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("AWS_ID", set_in_kwargs=True)},
    )
    direction: LinkDirection = LinkDirection.INWARD
    rel_label: str = "RESOURCE"
    properties: AWSBedrockAgentCoreRuntimeToAWSAccountRelProperties = (
        AWSBedrockAgentCoreRuntimeToAWSAccountRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToAWSRoleRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToAWSRoleRel(CartographyRelSchema):
    """The runtime runs as the IAM role."""

    target_node_label: str = "AWSRole"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"arn": PropertyRef("roleArn")},
    )
    direction: LinkDirection = LinkDirection.OUTWARD
    rel_label: str = "HAS_ROLE"
    properties: AWSBedrockAgentCoreRuntimeToAWSRoleRelProperties = (
        AWSBedrockAgentCoreRuntimeToAWSRoleRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToGatewayRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToGatewayRel(CartographyRelSchema):
    """The runtime's environment names the gateway."""

    target_node_label: str = "AWSBedrockAgentCoreGateway"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("gateway_arns", one_to_many=True)},
    )
    direction: LinkDirection = LinkDirection.OUTWARD
    rel_label: str = "USES_GATEWAY"
    properties: AWSBedrockAgentCoreRuntimeToGatewayRelProperties = (
        AWSBedrockAgentCoreRuntimeToGatewayRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToRuntimeRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeToRuntimeRel(CartographyRelSchema):
    """The runtime's environment names another runtime, such as an MCP server."""

    target_node_label: str = "AWSBedrockAgentCoreRuntime"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("called_runtime_arns", one_to_many=True)},
    )
    direction: LinkDirection = LinkDirection.OUTWARD
    rel_label: str = "USES_RUNTIME"
    properties: AWSBedrockAgentCoreRuntimeToRuntimeRelProperties = (
        AWSBedrockAgentCoreRuntimeToRuntimeRelProperties()
    )


@dataclass(frozen=True)
class AWSBedrockAgentCoreRuntimeSchema(CartographyNodeSchema):
    """
    An agent or MCP server hosted on Amazon Bedrock [AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agents-tools-runtime.html).
    Its environment variables are read to find the gateways and runtimes it calls and are
    never stored.
    """

    label: str = "AWSBedrockAgentCoreRuntime"
    properties: AWSBedrockAgentCoreRuntimeNodeProperties = (
        AWSBedrockAgentCoreRuntimeNodeProperties()
    )
    sub_resource_relationship: AWSBedrockAgentCoreRuntimeToAWSAccountRel = (
        AWSBedrockAgentCoreRuntimeToAWSAccountRel()
    )
    other_relationships: OtherRelationships = OtherRelationships(
        [
            AWSBedrockAgentCoreRuntimeToAWSRoleRel(),
            AWSBedrockAgentCoreRuntimeToGatewayRel(),
            AWSBedrockAgentCoreRuntimeToRuntimeRel(),
        ],
    )
