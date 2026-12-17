"""Create the AWS resources required by FrostGrid in LocalStack."""
import boto3
from app import config


def client(name):
    return boto3.client(name, region_name=config.AWS_REGION, endpoint_url=config.AWS_ENDPOINT_URL,
                        aws_access_key_id="test", aws_secret_access_key="test")


def ensure_table(db, name, key):
    names = db.list_tables()["TableNames"]
    if name not in names:
        db.create_table(TableName=name, KeySchema=[{"AttributeName": key, "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": key, "AttributeType": "S"}], BillingMode="PAY_PER_REQUEST")
        db.get_waiter("table_exists").wait(TableName=name)


def main():
    db = client("dynamodb")
    ensure_table(db, config.INVENTORY_TABLE, "resource_type")
    ensure_table(db, config.REQUESTS_TABLE, "request_id")
    sns = client("sns")
    topic_arn = sns.create_topic(Name="frostgrid-allocation-notifications")["TopicArn"]
    sqs = client("sqs")
    queue_url = sqs.create_queue(QueueName="frostgrid-background-tasks")["QueueUrl"]
    queue_arn = sqs.get_queue_attributes(QueueUrl=queue_url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    events = client("events")
    try:
        events.create_event_bus(Name=config.EVENT_BUS_NAME)
    except events.exceptions.ResourceAlreadyExistsException:
        pass
    bus_arn = events.describe_event_bus(Name=config.EVENT_BUS_NAME)["Arn"]
    for name, target_arn in [("frostgrid-notify", topic_arn), ("frostgrid-background", queue_arn)]:
        try:
            rule_arn = events.put_rule(Name=name, EventBusName=config.EVENT_BUS_NAME,
                EventPattern='{"source":["frostgrid.requests"],"detail-type":["ResourceAllocated"]}', State="ENABLED")["RuleArn"]
            events.put_targets(Rule=name, EventBusName=config.EVENT_BUS_NAME,
                Targets=[{"Id": "target-1", "Arn": target_arn}])
        except Exception as exc:
            print(f"Rule setup note for {name}: {exc}")
    print("FrostGrid LocalStack resources are ready.")
    print("SNS topic:", topic_arn, "SQS queue:", queue_url, "Event bus:", bus_arn)


if __name__ == "__main__":
    main()
