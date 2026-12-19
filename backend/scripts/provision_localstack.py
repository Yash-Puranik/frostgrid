
"""Provision FrostGrid infrastructure on LocalStack."""
import tempfile
import shutil
import subprocess
import sys
import io
import json
import time
import zipfile
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import config


# --------------------------------------------------
# Configuration
# --------------------------------------------------

ACCOUNT_ID = "000000000000"

CENTRAL_FUNCTION = "frostgrid-central"
BACKGROUND_FUNCTION = "frostgrid-background"

ROLE_NAME = "frostgrid-lambda-execution-role"
ROLE_ARN = f"arn:aws:iam::{ACCOUNT_ID}:role/{ROLE_NAME}"

TOPIC_NAME = "frostgrid-allocation-notifications"
QUEUE_NAME = "frostgrid-background-tasks"
RULE_NAME = "frostgrid-allocation-routing"
API_NAME = "frostgrid-api"
API_STAGE = "local"

BACKEND_DIR = Path(__file__).resolve().parents[1]

# Endpoint reachable from inside LocalStack Lambda execution containers.
# This is intentionally separate from the host-side endpoint in app.config.
LAMBDA_ENDPOINT = "http://localhost.localstack.cloud:4566"


# --------------------------------------------------
# AWS clients
# --------------------------------------------------

def client(name):
    return boto3.client(
        name,
        region_name=config.AWS_REGION,
        endpoint_url=config.AWS_ENDPOINT_URL,
        aws_access_key_id="test",
        aws_secret_access_key="test",
    )


# --------------------------------------------------
# DynamoDB
# --------------------------------------------------


def ensure_table(db, name, key):
    try:
        db.describe_table(TableName=name)
        print(f"DynamoDB table already exists: {name}")
        return

    except db.exceptions.ResourceNotFoundException:
        pass

    db.create_table(
        TableName=name,
        KeySchema=[
            {"AttributeName": key, "KeyType": "HASH"}
        ],
        AttributeDefinitions=[
            {"AttributeName": key, "AttributeType": "S"}
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    db.get_waiter("table_exists").wait(TableName=name)
    print(f"Created DynamoDB table: {name}")



def provision_dynamodb():
    db = client("dynamodb")

    ensure_table(
        db,
        config.INVENTORY_TABLE,
        "resource_type",
    )

    ensure_table(
        db,
        config.REQUESTS_TABLE,
        "request_id",
    )
# --------------------------------------------------
# SNS and SQS
# --------------------------------------------------

def provision_messaging():
    sns = client("sns")
    sqs = client("sqs")

    topic_arn = sns.create_topic(
        Name=TOPIC_NAME
    )["TopicArn"]

    queue_url = sqs.create_queue(
        QueueName=QUEUE_NAME
    )["QueueUrl"]

    queue_attributes = sqs.get_queue_attributes(
        QueueUrl=queue_url,
        AttributeNames=["QueueArn"],
    )["Attributes"]

    queue_arn = queue_attributes["QueueArn"]

    print("SNS topic:", topic_arn)
    print("SQS queue:", queue_url)

    return topic_arn, queue_url, queue_arn


# --------------------------------------------------
# IAM execution role and application permissions
# --------------------------------------------------

def provision_lambda_role(topic_arn, queue_arn):
    iam = client("iam")

    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "lambda.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }

    try:
        iam.create_role(
            RoleName=ROLE_NAME,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
        )
        print("Created Lambda execution role.")
    except iam.exceptions.EntityAlreadyExistsException:
        print("Lambda execution role already exists.")

    iam.attach_role_policy(
        RoleName=ROLE_NAME,
        PolicyArn=(
            "arn:aws:iam::aws:policy/"
            "service-role/AWSLambdaBasicExecutionRole"
        ),
    )

    inventory_arn = (
        f"arn:aws:dynamodb:{config.AWS_REGION}:{ACCOUNT_ID}:"
        f"table/{config.INVENTORY_TABLE}"
    )
    requests_arn = (
        f"arn:aws:dynamodb:{config.AWS_REGION}:{ACCOUNT_ID}:"
        f"table/{config.REQUESTS_TABLE}"
    )
    event_bus_arn = (
        f"arn:aws:events:{config.AWS_REGION}:{ACCOUNT_ID}:"
        f"event-bus/{config.EVENT_BUS_NAME}"
    )

    application_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "FrostGridDynamoDBAccess",
                "Effect": "Allow",
                "Action": [
                    "dynamodb:DescribeTable",
                    "dynamodb:GetItem",
                    "dynamodb:Scan",
                    "dynamodb:UpdateItem",
                    "dynamodb:TransactWriteItems",
                ],
                "Resource": [inventory_arn, requests_arn],
            },
            {
                "Sid": "PublishAllocationEvents",
                "Effect": "Allow",
                "Action": ["events:PutEvents"],
                "Resource": event_bus_arn,
            },
            {
                "Sid": "ConsumeBackgroundQueue",
                "Effect": "Allow",
                "Action": [
                    "sqs:ReceiveMessage",
                    "sqs:DeleteMessage",
                    "sqs:GetQueueAttributes",
                    "sqs:ChangeMessageVisibility",
                ],
                "Resource": queue_arn,
            },
        ],
    }

    iam.put_role_policy(
        RoleName=ROLE_NAME,
        PolicyName="FrostGridApplicationPermissions",
        PolicyDocument=json.dumps(application_policy),
    )

    iam.get_waiter("role_exists").wait(RoleName=ROLE_NAME)

    # Allow IAM role changes to propagate before Lambda creation.
    time.sleep(2)

    return ROLE_ARN


# --------------------------------------------------
# Lambda packaging
# --------------------------------------------------


def create_lambda_package(handler_directory):
    package = io.BytesIO()

    # Locate the dependency manifest.
    requirements_candidates = [
        BACKEND_DIR / "requirements.txt",
        BACKEND_DIR / "req.txt",
    ]

    requirements_file = next(
        (path for path in requirements_candidates if path.is_file()),
        None,
    )

    if requirements_file is None:
        raise FileNotFoundError(
            "Could not find requirements.txt or req.txt "
            f"inside {BACKEND_DIR}"
        )

    with tempfile.TemporaryDirectory() as temp_dir:
        package_dir = Path(temp_dir)

        # Install dependencies directly into the Lambda package.
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--no-compile",
                "--target",
                str(package_dir),
                "-r",
                str(requirements_file),
            ],
            check=True,
        )

        # Include shared application code and Lambda handler.
        directories = [
            BACKEND_DIR / "app",
            BACKEND_DIR / handler_directory,
        ]

        for source_dir in directories:
            if not source_dir.is_dir():
                raise FileNotFoundError(
                    f"Lambda source directory not found: {source_dir}"
                )

            shutil.copytree(
                source_dir,
                package_dir / source_dir.name,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns(
                    "__pycache__",
                    "*.pyc",
                ),
            )

        # Build deployment ZIP.
        with zipfile.ZipFile(
            package,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
        ) as archive:

            for file in package_dir.rglob("*"):
                if file.is_file():
                    archive.write(
                        file,
                        file.relative_to(package_dir),
                    )

        # Verify the dotenv dependency is present.
        with zipfile.ZipFile(package, "r") as archive:
            if "dotenv/__init__.py" not in archive.namelist():
                raise RuntimeError(
                    "python-dotenv is missing from Lambda package!"
                )

        print(
            f"Lambda package built successfully: {handler_directory}"
        )

    return package.getvalue()



# --------------------------------------------------
# Lambda deployment
# --------------------------------------------------

def deploy_lambda(name, handler, handler_directory, role_arn):
    lambda_client = client("lambda")

    package = create_lambda_package(handler_directory)

    environment = {
        "Variables": {
            "AWS_DEFAULT_REGION": config.AWS_REGION,
            "AWS_REGION": config.AWS_REGION,

            # Lambda runs in a separate execution container.
            "AWS_ENDPOINT_URL": LAMBDA_ENDPOINT,

            "INVENTORY_TABLE": config.INVENTORY_TABLE,
            "REQUESTS_TABLE": config.REQUESTS_TABLE,
            "EVENT_BUS_NAME": config.EVENT_BUS_NAME,
        }
    }

    try:
        lambda_client.get_function(FunctionName=name)

        lambda_client.update_function_code(
            FunctionName=name,
            ZipFile=package,
        )

        lambda_client.get_waiter("function_updated_v2").wait(
            FunctionName=name
        )

        lambda_client.update_function_configuration(
            FunctionName=name,
            Role=role_arn,
            Runtime="python3.11",
            Handler=handler,
            Timeout=30,
            MemorySize=256,
            Environment=environment,
        )

        lambda_client.get_waiter("function_updated_v2").wait(
            FunctionName=name
        )

        print(f"Updated Lambda function: {name}")

    except lambda_client.exceptions.ResourceNotFoundException:
        lambda_client.create_function(
            FunctionName=name,
            Runtime="python3.11",
            Role=role_arn,
            Handler=handler,
            Code={"ZipFile": package},
            Timeout=30,
            MemorySize=256,
            Environment=environment,
            Publish=False,
        )

        lambda_client.get_waiter("function_active").wait(
            FunctionName=name
        )

        print(f"Created Lambda function: {name}")


# --------------------------------------------------
# EventBridge and target permissions
# --------------------------------------------------

def provision_eventbridge(topic_arn, queue_url, queue_arn):
    events = client("events")
    sns = client("sns")
    sqs = client("sqs")

    try:
        events.create_event_bus(Name=config.EVENT_BUS_NAME)
    except events.exceptions.ResourceAlreadyExistsException:
        pass

    bus = events.describe_event_bus(Name=config.EVENT_BUS_NAME)
    bus_arn = bus["Arn"]

    rule = events.put_rule(
        Name=RULE_NAME,
        EventBusName=config.EVENT_BUS_NAME,
        EventPattern=json.dumps({
            "source": ["frostgrid.requests"],
            "detail-type": ["ResourceAllocated"],
        }),
        State="ENABLED",
    )

    rule_arn = rule["RuleArn"]

    sns_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "AllowEventBridgePublish",
                "Effect": "Allow",
                "Principal": {"Service": "events.amazonaws.com"},
                "Action": "sns:Publish",
                "Resource": topic_arn,
                "Condition": {
                    "ArnEquals": {"aws:SourceArn": rule_arn}
                },
            }
        ],
    }

    sns.set_topic_attributes(
        TopicArn=topic_arn,
        AttributeName="Policy",
        AttributeValue=json.dumps(sns_policy),
    )

    sqs_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "AllowEventBridgeSendMessage",
                "Effect": "Allow",
                "Principal": {"Service": "events.amazonaws.com"},
                "Action": "sqs:SendMessage",
                "Resource": queue_arn,
                "Condition": {
                    "ArnEquals": {"aws:SourceArn": rule_arn}
                },
            }
        ],
    }

    sqs.set_queue_attributes(
        QueueUrl=queue_url,
        Attributes={"Policy": json.dumps(sqs_policy)},
    )

    events.put_targets(
        Rule=RULE_NAME,
        EventBusName=config.EVENT_BUS_NAME,
        Targets=[
            {"Id": "sns-notification-target", "Arn": topic_arn},
            {"Id": "sqs-background-target", "Arn": queue_arn},
        ],
    )

    print("EventBridge bus:", bus_arn)
    print("EventBridge rule:", rule_arn)


# --------------------------------------------------
# SQS -> Background Lambda
# --------------------------------------------------

def configure_sqs_trigger(queue_arn):
    lambda_client = client("lambda")

    mappings = lambda_client.list_event_source_mappings(
        FunctionName=BACKGROUND_FUNCTION,
        EventSourceArn=queue_arn,
    )["EventSourceMappings"]

    if mappings:
        mapping = mappings[0]

        lambda_client.update_event_source_mapping(
            UUID=mapping["UUID"],
            Enabled=True,
            BatchSize=10,
            FunctionResponseTypes=["ReportBatchItemFailures"],
        )

        print("Updated existing SQS event source mapping.")
        return

    lambda_client.create_event_source_mapping(
        EventSourceArn=queue_arn,
        FunctionName=BACKGROUND_FUNCTION,
        Enabled=True,
        BatchSize=10,
        FunctionResponseTypes=["ReportBatchItemFailures"],
    )

    print("Configured SQS -> Background Lambda trigger.")


# --------------------------------------------------
# API Gateway -> Central Lambda
# --------------------------------------------------

def ensure_api_method(api_client, api_id, resource_id):
    try:
        api_client.get_method(
            restApiId=api_id,
            resourceId=resource_id,
            httpMethod="ANY",
        )
    except api_client.exceptions.NotFoundException:
        api_client.put_method(
            restApiId=api_id,
            resourceId=resource_id,
            httpMethod="ANY",
            authorizationType="NONE",
        )


def provision_api_gateway():
    api_client = client("apigateway")
    lambda_client = client("lambda")

    central_arn = lambda_client.get_function(
        FunctionName=CENTRAL_FUNCTION
    )["Configuration"]["FunctionArn"]

    apis = api_client.get_rest_apis()["items"]

    existing = next(
        (api for api in apis if api["name"] == API_NAME),
        None,
    )

    if existing:
        api_id = existing["id"]
        print("Reusing API Gateway:", api_id)
    else:
        api_id = api_client.create_rest_api(
            name=API_NAME,
            description="FrostGrid REST API",
            endpointConfiguration={"types": ["REGIONAL"]},
        )["id"]
        print("Created API Gateway:", api_id)

    resources = api_client.get_resources(restApiId=api_id)["items"]

    root_resource = next(
        resource for resource in resources
        if resource["path"] == "/"
    )

    proxy_resource = next(
        (
            resource for resource in resources
            if resource["path"] == "/{proxy+}"
        ),
        None,
    )

    if proxy_resource is None:
        proxy_resource = api_client.create_resource(
            restApiId=api_id,
            parentId=root_resource["id"],
            pathPart="{proxy+}",
        )

    integration_uri = (
        f"arn:aws:apigateway:{config.AWS_REGION}:lambda:path/"
        f"2015-03-31/functions/{central_arn}/invocations"
    )

    for resource_id in [root_resource["id"], proxy_resource["id"]]:
        ensure_api_method(api_client, api_id, resource_id)

        api_client.put_integration(
            restApiId=api_id,
            resourceId=resource_id,
            httpMethod="ANY",
            type="AWS_PROXY",
            integrationHttpMethod="POST",
            uri=integration_uri,
        )

    # Allow API Gateway to invoke the central Lambda.
    source_arn = (
        f"arn:aws:execute-api:{config.AWS_REGION}:{ACCOUNT_ID}:"
        f"{api_id}/*/*/*"
    )

    try:
        lambda_client.add_permission(
            FunctionName=CENTRAL_FUNCTION,
            StatementId="AllowFrostGridApiGatewayInvoke",
            Action="lambda:InvokeFunction",
            Principal="apigateway.amazonaws.com",
            SourceArn=source_arn,
        )
    except lambda_client.exceptions.ResourceConflictException:
        print("API Gateway Lambda permission already exists.")

    deployment = api_client.create_deployment(
        restApiId=api_id,
        stageName=API_STAGE,
        description="FrostGrid LocalStack deployment",
    )

    api_url = (
        f"{config.AWS_ENDPOINT_URL.rstrip('/')}/restapis/"
        f"{api_id}/{API_STAGE}/_user_request_"
    )

    print("API Gateway deployment:", deployment["id"])
    print("FrostGrid API URL:", api_url)

    return api_url


# --------------------------------------------------
# Main provisioning flow
# --------------------------------------------------

def main():
    print("Starting FrostGrid infrastructure provisioning...")

    provision_dynamodb()

    topic_arn, queue_url, queue_arn = provision_messaging()

    role_arn = provision_lambda_role(topic_arn, queue_arn)

    deploy_lambda(
        CENTRAL_FUNCTION,
        "central_lambda.handler.lambda_handler",
        "central_lambda",
        role_arn,
    )

    deploy_lambda(
        BACKGROUND_FUNCTION,
        "background_lambda.handler.lambda_handler",
        "background_lambda",
        role_arn,
    )

    provision_eventbridge(topic_arn, queue_url, queue_arn)

    configure_sqs_trigger(queue_arn)

    api_url = provision_api_gateway()

    print("\nFrostGrid provisioning completed.")
    print("Central Lambda:", CENTRAL_FUNCTION)
    print("Background Lambda:", BACKGROUND_FUNCTION)
    print("SNS topic:", topic_arn)
    print("SQS queue:", queue_url)
    print("API Gateway:", api_url)


if __name__ == "__main__":
    main()