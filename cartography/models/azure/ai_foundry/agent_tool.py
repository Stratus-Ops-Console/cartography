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


# --- Node Definitions ---
@dataclass(frozen=True)
class AzureAIFoundryAgentToolProperties(CartographyNodeProperties):
    id: PropertyRef = PropertyRef(
        "id",
        description=(
            "Synthetic unique id of the tool: the agent's id plus "
            "/tools/<position in the agent's definition>."
        ),
    )
    type: PropertyRef = PropertyRef(
        "type",
        extra_index=True,
        description='Kind of tool (e.g. "mcp", "azure_ai_search", "openapi").',
    )
    name: PropertyRef = PropertyRef(
        "name",
        description=(
            "Label of the tool in the agent's definition: the MCP server label, "
            "or the function or API name."
        ),
    )
    server_url: PropertyRef = PropertyRef(
        "server_url",
        extra_index=True,
        description=(
            "Address the tool calls, for MCP servers, OpenAPI tools and "
            "agent-to-agent endpoints. The query string and any userinfo are "
            "removed because they can carry credentials."
        ),
    )
    connector_id: PropertyRef = PropertyRef(
        "connector_id",
        description=(
            "Service connector used instead of a server address "
            '(e.g. "connector_sharepoint").'
        ),
    )
    allowed_tools: PropertyRef = PropertyRef(
        "allowed_tools",
        description=(
            "Names of the MCP server's tools this agent may call. Empty when the "
            "definition does not restrict them."
        ),
    )
    read_only_tools: PropertyRef = PropertyRef(
        "read_only_tools",
        description=(
            "True when the definition limits the agent to MCP tools annotated as "
            "read-only."
        ),
    )
    read_operations: PropertyRef = PropertyRef(
        "read_operations",
        description="Operations of an OpenAPI tool that only read (GET, HEAD).",
    )
    write_operations: PropertyRef = PropertyRef(
        "write_operations",
        description=(
            "Operations of an OpenAPI tool that can change data (POST, PUT, PATCH, "
            "DELETE)."
        ),
    )
    require_approval: PropertyRef = PropertyRef(
        "require_approval",
        description=(
            'Whether calls need approval: "always", "never", or "custom" when the '
            "definition sets it per tool."
        ),
    )
    has_authorization: PropertyRef = PropertyRef(
        "has_authorization",
        description=(
            "Whether an access token is written into the tool's definition instead "
            "of being held by a connection. The token itself is not collected."
        ),
    )
    index_names: PropertyRef = PropertyRef(
        "index_names",
        description="Azure AI Search indexes the tool queries.",
    )
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


# --- Relationship Definitions ---
@dataclass(frozen=True)
class AzureAIFoundryAgentToolToSubscriptionRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AzureAIFoundryAgentToolToSubscriptionRel(CartographyRelSchema):
    """An Azure subscription contains the agent tool as a resource."""

    target_node_label: str = "AzureSubscription"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("AZURE_SUBSCRIPTION_ID", set_in_kwargs=True)},
    )
    direction: LinkDirection = LinkDirection.INWARD
    rel_label: str = "RESOURCE"
    properties: AzureAIFoundryAgentToolToSubscriptionRelProperties = (
        AzureAIFoundryAgentToolToSubscriptionRelProperties()
    )


@dataclass(frozen=True)
class AzureAIFoundryAgentToolToAgentRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AzureAIFoundryAgentToolToAgentRel(CartographyRelSchema):
    """The agent's latest version can invoke the tool."""

    target_node_label: str = "AzureAIFoundryAgent"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("agent_id")},
    )
    direction: LinkDirection = LinkDirection.INWARD
    rel_label: str = "HAS_TOOL"
    properties: AzureAIFoundryAgentToolToAgentRelProperties = (
        AzureAIFoundryAgentToolToAgentRelProperties()
    )


@dataclass(frozen=True)
class AzureAIFoundryAgentToolToConnectionRelProperties(CartographyRelProperties):
    lastupdated: PropertyRef = PropertyRef("lastupdated", set_in_kwargs=True)


@dataclass(frozen=True)
class AzureAIFoundryAgentToolToConnectionRel(CartographyRelSchema):
    """The tool authenticates to its target with the connection."""

    target_node_label: str = "AzureAIFoundryConnection"
    target_node_matcher: TargetNodeMatcher = make_target_node_matcher(
        {"id": PropertyRef("connection_ids", one_to_many=True)},
    )
    direction: LinkDirection = LinkDirection.OUTWARD
    rel_label: str = "USES_CONNECTION"
    properties: AzureAIFoundryAgentToolToConnectionRelProperties = (
        AzureAIFoundryAgentToolToConnectionRelProperties()
    )


# --- Main Schema ---
@dataclass(frozen=True)
class AzureAIFoundryAgentToolSchema(CartographyNodeSchema):
    """
    One tool in the latest version of an Azure AI Foundry agent: an MCP server,
    a search index, an OpenAPI endpoint, or a built-in tool. Authorization
    tokens and request headers set on the tool are never collected.
    """

    label: str = "AzureAIFoundryAgentTool"
    properties: AzureAIFoundryAgentToolProperties = AzureAIFoundryAgentToolProperties()
    sub_resource_relationship: AzureAIFoundryAgentToolToSubscriptionRel = (
        AzureAIFoundryAgentToolToSubscriptionRel()
    )
    other_relationships: OtherRelationships = OtherRelationships(
        [
            AzureAIFoundryAgentToolToAgentRel(),
            AzureAIFoundryAgentToolToConnectionRel(),
        ],
    )
