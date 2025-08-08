import json
import os
import sys
import pytest
import requests
import logging
from pytest_bdd import scenario, given, when, then
from dotenv import load_dotenv
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from api.urlpaths.paths import VPC_CREATE

# Configure logging and debug imports
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("[DEBUG] ------ BEGIN test_vpc_creation.py ------")
print(f"[DEBUG]      loaded in cwd={os.getcwd()}")
print(f"[DEBUG]      ../features/create_vpc.feature exists={os.path.exists('../features/create_vpc.feature')}")
#print(f"[DEBUG]      tests/test_vpc_creation.py exists={os.path.exists('tests/test_vpc_creation.py')}")

@scenario("../features/create_vpc.feature", "Create VPC with valid input")
def test_create_vpc():
    print("[DEBUG] test_create_vpc scenario loaded")
    pass

@pytest.fixture
@given("a VPC input json file")
def vpc_data():
    data_file = os.getenv("TEST_DATA_FILE")
    print(f"[DEBUG] @given step called, TEST_DATA_FILE={data_file}, exists={os.path.exists(data_file) if data_file else None}")
    if not data_file or not os.path.exists(data_file):
        raise FileNotFoundError(f"TEST_DATA_FILE environment variable not found or file missing: {data_file}")
    with open(data_file) as f:
        return json.load(f)

@when("I call the VPC creation API")
def call_vpc_api(vpc_data):
    print(f"[DEBUG] @when step called, vpc_data={vpc_data}")
    load_dotenv("configs/qa.env")
    base_url = os.getenv("izo_mcn_url")
    url = base_url + VPC_CREATE
    print(f"[DEBUG] Posting to URL: {url}")
    
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "X-TenantID": "tata",
        "organization-name": "caltestorg",
        "autoDiscovery": "False"
}

    
    print(f"[DEBUG] Headers: {headers}")
    print(f"[DEBUG] VPC data: {vpc_data}")
    try:
        response = requests.post(url=url, json=vpc_data, headers=headers, timeout=90)
        print(f"[DEBUG] API response text: {response.text}")
        logger.info(f"VPC creation request sent to {url} with payload: {vpc_data}")
        response.raise_for_status()
        data = response.json()
        logger.info(f"VPC creation API response: {data}")
        match data:
            case {"vpcId": str(vpc_id)} if vpc_id:
                with open("generated_vpc_id.txt", "w") as f:
                    f.write(vpc_id)
                print(f"[DEBUG] VPC ID {vpc_id} written to generated_vpc_id.txt")
            case _:
                logger.error(f"Unexpected response from VPC creation: {data}")
                print(f"[DEBUG] Unexpected API response: {data}")
                raise AssertionError(f"Unexpected VPC API response: {data}")
    except Exception as e:
        logger.exception(f"Exception during VPC creation: {e}")
        print(f"[DEBUG] Exception during API call: {e}")
        raise

@then("the VPC should be successfully created")
def verify_vpc_created():
    file_exists = os.path.isfile("generated_vpc_id.txt")
    print(f"[DEBUG] @then step called, generated_vpc_id.txt exists={file_exists}")
    assert file_exists, "VPC ID file not created"
    
    
 