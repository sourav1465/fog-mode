"""Create the Fog Mode DynamoDB table in LocalStack and add a demo trip."""
import boto3

dynamodb = boto3.resource("dynamodb", endpoint_url="http://localhost:4566",
                          region_name="ap-south-1",
                          aws_access_key_id="test", aws_secret_access_key="test")

TABLE = "FogModeTrips"
if TABLE not in [t.name for t in dynamodb.tables.all()]:
    dynamodb.create_table(
        TableName=TABLE,
        KeySchema=[{"AttributeName": "trip_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "trip_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    ).wait_until_exists()
    print(f"Created table {TABLE}")

dynamodb.Table(TABLE).put_item(Item={
    "trip_id": "demo-1",
    "train_no": "16535",
    "arrival": "2026-12-17 21:40",
    "departure": "2026-12-17 23:40",
    "platform_change_min": 15,
})
print("Demo trip saved:", dynamodb.Table(TABLE).scan()["Items"])