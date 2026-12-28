from datetime import datetime
from datetime import timezone

ACCOUNT_ID = "000000000000"
REGION = "us-east-1"
PREFIX = f"arn:aws:bedrock-agentcore:{REGION}:{ACCOUNT_ID}"

GATEWAY_ID = "booking-tools-a1b2c3d4e5"
GATEWAY_ARN = f"{PREFIX}:gateway/{GATEWAY_ID}"
AGENT_RUNTIME_ARN = f"{PREFIX}:runtime/concierge-AAAAAAAAAA"
MCP_RUNTIME_ARN = f"{PREFIX}:runtime/pricing_mcp-BBBBBBBBBB"
GATEWAY_ROLE_ARN = f"arn:aws:iam::{ACCOUNT_ID}:role/booking-gateway"
AGENT_ROLE_ARN = f"arn:aws:iam::{ACCOUNT_ID}:role/concierge"
LAMBDA_ARN = f"arn:aws:lambda:{REGION}:{ACCOUNT_ID}:function:bookings"

CREATED = datetime(2026, 11, 1, tzinfo=timezone.utc)

# An inline OpenAPI definition arrives as text, JSON or YAML.
ORDERS_API = """
openapi: 3.0.3
info: {title: Orders, version: "1"}
paths:
  /orders:
    parameters: []
    get: {operationId: listOrders}
    post: {operationId: createOrder}
  /orders/{id}:
    delete: {}
"""

# get_gateway, each with its get_gateway_target responses.
GATEWAYS = [
    {
        "gatewayArn": GATEWAY_ARN,
        "gatewayId": GATEWAY_ID,
        "gatewayUrl": f"https://{GATEWAY_ID}.gateway.bedrock-agentcore.{REGION}.amazonaws.com/mcp",
        "name": "booking-tools",
        "status": "READY",
        "protocolType": "MCP",
        "authorizerType": "CUSTOM_JWT",
        "authorizerConfiguration": {
            "customJWTAuthorizer": {"discoveryUrl": "https://idp.example.com"}
        },
        "roleArn": GATEWAY_ROLE_ARN,
        "createdAt": CREATED,
        "updatedAt": CREATED,
        "targets": [
            {
                "gatewayArn": GATEWAY_ARN,
                "targetId": "TARGETLAMB",
                "name": "bookings",
                "status": "READY",
                "targetConfiguration": {
                    "mcp": {
                        "lambda": {
                            # A target can name an alias or version.
                            "lambdaArn": f"{LAMBDA_ARN}:live",
                            "toolSchema": {
                                "inlinePayload": [
                                    {"name": "find_booking", "description": "Find"},
                                    {"name": "cancel_booking", "description": "Cancel"},
                                ]
                            },
                        }
                    }
                },
                "credentialProviderConfigurations": [
                    {"credentialProviderType": "GATEWAY_IAM_ROLE"}
                ],
            },
            {
                "gatewayArn": GATEWAY_ARN,
                "targetId": "TARGETMCP1",
                "name": "pricing",
                "status": "READY",
                "targetConfiguration": {
                    "mcp": {
                        "mcpServer": {
                            "endpoint": (
                                f"https://bedrock-agentcore.{REGION}.amazonaws.com/runtimes/"
                                + MCP_RUNTIME_ARN.replace(":", "%3A").replace(
                                    "/", "%2F"
                                )
                                + "/invocations?qualifier=DEFAULT"
                            )
                        }
                    }
                },
                "credentialProviderConfigurations": [
                    {"credentialProviderType": "OAUTH"}
                ],
            },
            {
                "gatewayArn": GATEWAY_ARN,
                "targetId": "TARGETMCP2",
                "name": "weather",
                "status": "READY",
                "targetConfiguration": {
                    "mcp": {
                        "mcpServer": {
                            "endpoint": "https://mcp.example.com/weather?key=SECRET-KEY"
                        }
                    }
                },
            },
            {
                "gatewayArn": GATEWAY_ARN,
                "targetId": "TARGETOAPI",
                "name": "orders",
                "status": "READY",
                "targetConfiguration": {
                    "mcp": {"openApiSchema": {"inlinePayload": ORDERS_API}}
                },
            },
        ],
    },
]

# get_agent_runtime responses.
RUNTIMES = [
    {
        "agentRuntimeArn": AGENT_RUNTIME_ARN,
        "agentRuntimeId": "concierge-AAAAAAAAAA",
        "agentRuntimeName": "concierge",
        "agentRuntimeVersion": "4",
        "status": "READY",
        "roleArn": AGENT_ROLE_ARN,
        "networkConfiguration": {"networkMode": "PUBLIC"},
        "protocolConfiguration": {"serverProtocol": "HTTP"},
        "agentRuntimeArtifact": {
            "containerConfiguration": {
                "containerUri": f"{ACCOUNT_ID}.dkr.ecr.{REGION}.amazonaws.com/concierge:4"
            }
        },
        "environmentVariables": {
            "GATEWAY_URL": f"https://{GATEWAY_ID}.gateway.bedrock-agentcore.{REGION}.amazonaws.com/mcp",
            "PRICING_MCP": MCP_RUNTIME_ARN,
            "CLIENT_SECRET": "SECRET-VALUE",
        },
        "createdAt": CREATED,
        "lastUpdatedAt": CREATED,
    },
    {
        "agentRuntimeArn": MCP_RUNTIME_ARN,
        "agentRuntimeId": "pricing_mcp-BBBBBBBBBB",
        "agentRuntimeName": "pricing_mcp",
        "agentRuntimeVersion": "1",
        "status": "READY",
        "roleArn": AGENT_ROLE_ARN,
        "networkConfiguration": {"networkMode": "VPC"},
        "protocolConfiguration": {"serverProtocol": "MCP"},
        "authorizerConfiguration": {
            "customJWTAuthorizer": {"discoveryUrl": "https://idp.example.com"}
        },
        "createdAt": CREATED,
        "lastUpdatedAt": CREATED,
    },
]
