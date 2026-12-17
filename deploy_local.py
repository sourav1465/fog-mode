"""Deploy the Fog Mode Lambda + an EventBridge schedule into LocalStack."""
import io
import json
import os
import zipfile
from pathlib import Path

import boto3
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = "http://localhost:4566"
REGION = "ap-south-1"
FUNCTION = "FogModeCheckTrips"
RULE = "FogModeSchedule"
SCHEDULE = os.getenv("DEMO_SCHEDULE") or "rate(1 minute)"  # 1 min for testing/demo

kwargs = dict(endpoint_url=ENDPOINT, region_name=REGION,
              aws_access_key_id="test", aws_secret_access_key="test")
lam = boto3.client("lambda", **kwargs)
events = boto3.client("events", **kwargs)


def zip_src() -> bytes:
    """Zip everything in src/ (code + data) into memory."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for path in Path("src").rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                z.write(path, path.relative_to("src"))
    return buffer.getvalue()


env = {"Variables": {
    "TRIPS_TABLE": "FogModeTrips",
    "DYNAMODB_ENDPOINT": "http://localhost.localstack.cloud:4566",
    "DYNAMODB_REGION": REGION,
    "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN", ""),
    "TELEGRAM_CHAT_ID": os.getenv("TELEGRAM_CHAT_ID", ""),
}}

# 1. Create or update the Lambda function
try:
    lam.get_function(FunctionName=FUNCTION)
    lam.update_function_code(FunctionName=FUNCTION, ZipFile=zip_src())
    lam.get_waiter("function_updated").wait(FunctionName=FUNCTION)
    lam.update_function_configuration(FunctionName=FUNCTION, Environment=env)
    print("Updated Lambda", FUNCTION)
except lam.exceptions.ResourceNotFoundException:
    lam.create_function(
        FunctionName=FUNCTION, Runtime="python3.13", Handler="app.lambda_handler",
        Role="arn:aws:iam::000000000000:role/lambda-role",  # LocalStack accepts a dummy role
        Code={"ZipFile": zip_src()}, Timeout=30, Environment=env,
    )
    lam.get_waiter("function_active").wait(FunctionName=FUNCTION)
    print("Created Lambda", FUNCTION)

arn = lam.get_function(FunctionName=FUNCTION)["Configuration"]["FunctionArn"]

# 2. Create the EventBridge rule and point it at the Lambda
rule_arn = events.put_rule(Name=RULE, ScheduleExpression=SCHEDULE, State="ENABLED")["RuleArn"]
events.put_targets(Rule=RULE, Targets=[{"Id": "check-trips", "Arn": arn}])

# 3. Allow EventBridge to invoke the Lambda
try:
    lam.add_permission(FunctionName=FUNCTION, StatementId="eventbridge-invoke",
                       Action="lambda:InvokeFunction", Principal="events.amazonaws.com",
                       SourceArn=rule_arn)
except lam.exceptions.ResourceConflictException:
    pass  # permission already exists

print(f"EventBridge rule {RULE} runs {FUNCTION} on {SCHEDULE}")

# 4. One manual run right now, so you don't have to wait for the first tick
result = lam.invoke(FunctionName=FUNCTION)
print("Test run:", json.loads(result["Payload"].read()))