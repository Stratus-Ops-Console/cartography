"""
Intel module for Amazon Bedrock AgentCore: gateways (one MCP endpoint in front of
many tools), the targets behind them, and the runtimes hosting agents and MCP servers.
"""

import logging
import re
from typing import Any
from urllib.parse import unquote

import boto3
import neo4j

from cartography.client.core.tx import load
from cartography.graph.job import GraphJob
from cartography.intel.aws.util.botocore_config import create_boto3_client
from cartography.intel.aws.util.botocore_config import get_botocore_config
from cartography.intel.common.tool_operations import split_openapi_operations
from cartography.intel.common.tool_operations import split_smithy_operations
from cartography.intel.common.tool_url import strip_url_secrets
from cartography.models.aws.bedrock.agentcore_gateway import (
    AWSBedrockAgentCoreGatewaySchema,
)
from cartography.models.aws.bedrock.agentcore_gateway_target import (
    AWSBedrockAgentCoreGatewayTargetSchema,
)
from cartography.models.aws.bedrock.agentcore_runtime import (
    AWSBedrockAgentCoreRuntimeSchema,
)
from cartography.util import aws_handle_regions
from cartography.util import timeit

logger = logging.getLogger(__name__)

SERVICE = "bedrock-agentcore-control"

# A runtime's invocation URL carries its (URL-encoded) ARN.
RUNTIME_ARN_RE = re.compile(
    r"arn:aws[\w-]*:bedrock-agentcore:[\w-]+:\d{12}:runtime/[\w-]+"
)

TARGET_TYPES = {
    "lambda": "lambda",
    "mcpServer": "mcp_server",
    "openApiSchema": "openapi",
    "smithyModel": "smithy",
}

# Targets made from an API definition, which says what each operation does.
OPERATION_SPLITTERS = {
    "openApiSchema": split_openapi_operations,
    "smithyModel": split_smithy_operations,
}


def _client(boto3_session: boto3.session.Session, region: str) -> Any:
    return create_boto3_client(
        boto3_session, SERVICE, region_name=region, config=get_botocore_config()
    )


@timeit
@aws_handle_regions
def get_gateways(
    boto3_session: boto3.session.Session, region: str
) -> list[dict[str, Any]]:
    """
    Retrieve every gateway in a region, each with its targets under "targets".
    """
    client = _client(boto3_session, region)
    gateways = []
    for page in client.get_paginator("list_gateways").paginate():
        for summary in page.get("items", []):
            gateway_id = summary["gatewayId"]
            gateway = client.get_gateway(gatewayIdentifier=gateway_id)
            targets = []
            paginator = client.get_paginator("list_gateway_targets")
            for target_page in paginator.paginate(gatewayIdentifier=gateway_id):
                for target in target_page.get("items", []):
                    targets.append(
                        client.get_gateway_target(
                            gatewayIdentifier=gateway_id, targetId=target["targetId"]
                        )
                    )
            gateway["targets"] = targets
            gateways.append(gateway)
    return gateways


@timeit
@aws_handle_regions
def get_agent_runtimes(
    boto3_session: boto3.session.Session, region: str
) -> list[dict[str, Any]]:
    client = _client(boto3_session, region)
    runtimes = []
    for page in client.get_paginator("list_agent_runtimes").paginate():
        for summary in page.get("agentRuntimes", []):
            runtimes.append(
                client.get_agent_runtime(agentRuntimeId=summary["agentRuntimeId"])
            )
    return runtimes


def transform_gateways(
    gateways: list[dict[str, Any]], region: str
) -> list[dict[str, Any]]:
    fields = (
        "gatewayArn",
        "gatewayId",
        "name",
        "description",
        "status",
        "gatewayUrl",
        "protocolType",
        "authorizerType",
        "roleArn",
        "createdAt",
        "updatedAt",
    )
    return [
        {**{field: gateway.get(field) for field in fields}, "Region": region}
        for gateway in gateways
    ]


def _unqualified_lambda_arn(arn: str | None) -> str | None:
    """A target may name a version or alias; AWSLambda nodes use the bare ARN."""
    return ":".join(arn.split(":")[:7]) if arn else None


def transform_gateway_targets(
    gateways: list[dict[str, Any]], region: str
) -> list[dict[str, Any]]:
    result = []
    for gateway in gateways:
        for target in gateway.get("targets", []):
            mcp = (target.get("targetConfiguration") or {}).get("mcp") or {}
            kind = next((k for k in TARGET_TYPES if k in mcp), None)
            lambda_config = mcp.get("lambda") or {}
            tools = (lambda_config.get("toolSchema") or {}).get("inlinePayload") or []
            read_tools: list[str] = []
            write_tools: list[str] = []
            if kind in OPERATION_SPLITTERS:
                # A definition kept in S3 is not fetched: that would need read
                # access to the bucket's contents.
                read_tools, write_tools = OPERATION_SPLITTERS[kind](
                    (mcp[kind] or {}).get("inlinePayload")
                )
            endpoint = (mcp.get("mcpServer") or {}).get("endpoint")
            runtime = RUNTIME_ARN_RE.search(unquote(endpoint or ""))
            result.append(
                {
                    "id": f"{gateway['gatewayArn']}/target/{target['targetId']}",
                    "gatewayArn": gateway["gatewayArn"],
                    "targetId": target["targetId"],
                    "name": target.get("name"),
                    "description": target.get("description"),
                    "status": target.get("status"),
                    "type": TARGET_TYPES[kind] if kind else None,
                    "endpoint": strip_url_secrets(endpoint),
                    "tool_names": [tool["name"] for tool in tools if tool.get("name")]
                    or sorted(read_tools + write_tools),
                    "read_tools": read_tools,
                    "write_tools": write_tools,
                    "credential_provider_types": [
                        provider["credentialProviderType"]
                        for provider in target.get("credentialProviderConfigurations")
                        or []
                        if provider.get("credentialProviderType")
                    ],
                    "lambda_arn": _unqualified_lambda_arn(
                        lambda_config.get("lambdaArn")
                    ),
                    "runtime_arn": runtime.group(0) if runtime else None,
                    "Region": region,
                }
            )
    return result


def transform_agent_runtimes(
    runtimes: list[dict[str, Any]], region: str
) -> list[dict[str, Any]]:
    result = []
    for runtime in runtimes:
        jwt = (runtime.get("authorizerConfiguration") or {}).get("customJWTAuthorizer")
        artifact = runtime.get("agentRuntimeArtifact") or {}
        result.append(
            {
                "agentRuntimeArn": runtime["agentRuntimeArn"],
                "agentRuntimeId": runtime.get("agentRuntimeId"),
                "agentRuntimeName": runtime.get("agentRuntimeName"),
                "agentRuntimeVersion": runtime.get("agentRuntimeVersion"),
                "description": runtime.get("description"),
                "status": runtime.get("status"),
                "roleArn": runtime.get("roleArn"),
                "createdAt": runtime.get("createdAt"),
                "lastUpdatedAt": runtime.get("lastUpdatedAt"),
                "server_protocol": (runtime.get("protocolConfiguration") or {}).get(
                    "serverProtocol"
                ),
                "network_mode": (runtime.get("networkConfiguration") or {}).get(
                    "networkMode"
                ),
                "authorizer_type": "CUSTOM_JWT" if jwt else "AWS_IAM",
                "container_uri": (artifact.get("containerConfiguration") or {}).get(
                    "containerUri"
                ),
                "gateway_arns": [],
                "called_runtime_arns": [],
                "Region": region,
            }
        )
    return result


def link_runtimes_to_tools(
    transformed_runtimes: list[dict[str, Any]],
    raw_runtimes: list[dict[str, Any]],
    transformed_gateways: list[dict[str, Any]],
) -> None:
    """
    Set each runtime's `gateway_arns` and `called_runtime_arns`.

    AWS has no API for "which gateway does this agent call", or which MCP server
    it calls without one. The address is configuration of the agent's own code,
    normally an environment variable, so a runtime is linked to a gateway or to
    another runtime when a value contains its id (part of both its URL and its
    ARN, with a random suffix). The values can hold secrets: they are only
    compared here, never logged or stored.
    """
    env_by_arn = {
        runtime["agentRuntimeArn"]: list(
            (runtime.get("environmentVariables") or {}).values()
        )
        for runtime in raw_runtimes
    }
    for runtime in transformed_runtimes:
        values = env_by_arn.get(runtime["agentRuntimeArn"], [])
        runtime["gateway_arns"] = [
            gateway["gatewayArn"]
            for gateway in transformed_gateways
            if gateway["gatewayId"] and any(gateway["gatewayId"] in v for v in values)
        ]
        runtime["called_runtime_arns"] = [
            other["agentRuntimeArn"]
            for other in transformed_runtimes
            if other is not runtime
            and other["agentRuntimeId"]
            and any(other["agentRuntimeId"] in v for v in values)
        ]


@timeit
def load_agentcore(
    neo4j_session: neo4j.Session,
    gateways: list[dict[str, Any]],
    runtimes: list[dict[str, Any]],
    targets: list[dict[str, Any]],
    aws_account_id: str,
    update_tag: int,
) -> None:
    # Gateways before runtimes (USES_GATEWAY), both before targets.
    for schema, data in (
        (AWSBedrockAgentCoreGatewaySchema(), gateways),
        (AWSBedrockAgentCoreRuntimeSchema(), runtimes),
        (AWSBedrockAgentCoreGatewayTargetSchema(), targets),
    ):
        load(
            neo4j_session,
            schema,
            data,
            AWS_ID=aws_account_id,
            lastupdated=update_tag,
        )


@timeit
def cleanup_agentcore(
    neo4j_session: neo4j.Session, common_job_parameters: dict[str, Any]
) -> None:
    for schema in (
        AWSBedrockAgentCoreGatewayTargetSchema(),
        AWSBedrockAgentCoreRuntimeSchema(),
        AWSBedrockAgentCoreGatewaySchema(),
    ):
        GraphJob.from_node_schema(schema, common_job_parameters).run(neo4j_session)


@timeit
def sync(
    neo4j_session: neo4j.Session,
    boto3_session: boto3.session.Session,
    regions: list[str],
    current_aws_account_id: str,
    update_tag: int,
    common_job_parameters: dict[str, Any],
) -> None:
    logger.info(
        "Syncing Bedrock AgentCore for account %s across %d regions",
        current_aws_account_id,
        len(regions),
    )
    gateways: list[dict[str, Any]] = []
    targets: list[dict[str, Any]] = []
    runtimes: list[dict[str, Any]] = []
    raw_runtimes: list[dict[str, Any]] = []
    for region in regions:
        region_gateways = get_gateways(boto3_session, region)
        gateways.extend(transform_gateways(region_gateways, region))
        targets.extend(transform_gateway_targets(region_gateways, region))
        region_runtimes = get_agent_runtimes(boto3_session, region)
        runtimes.extend(transform_agent_runtimes(region_runtimes, region))
        raw_runtimes.extend(region_runtimes)

    # After every region: an agent can call a gateway in another one.
    link_runtimes_to_tools(runtimes, raw_runtimes, gateways)
    load_agentcore(
        neo4j_session, gateways, runtimes, targets, current_aws_account_id, update_tag
    )
    cleanup_agentcore(neo4j_session, common_job_parameters)
