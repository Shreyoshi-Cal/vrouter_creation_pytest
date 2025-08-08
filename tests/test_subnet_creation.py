import json
import os
import sys
import pytest
import requests
import logging
from pytest_bdd import scenario, given, when, then
from dotenv import load_dotenv
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from api.urlpaths.paths import SUBNET_CREATE


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@scenario("../features/create_subnet.feature", "Create a Subnet in a VPC")
def test_create_subnet():
    print("[DEBUG] test_create_vpc scenario loaded")
    pass

@pytest.fixture
@given("a Subnet input json file")
def subnet_data():
    with open("subnet_data.json") as f:
        return json.load(f)

@when("I call the Subnet creation API")
def call_subnet_api(subnet_data):
    load_dotenv("configs/qa.env")
    base_url = os.getenv("izo_mcn_url")
    url = base_url + SUBNET_CREATE
    print(f"[DEBUG] Posting to URL: {url}")
    
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "X-TenantID": "tata",
        "organization-name": "caltestorg",
        "autoDiscovery": "False"
}

    
    print(f"[DEBUG] Headers: {headers}")
    print(f"[DEBUG] Subnet data: {subnet_data}")
    try:
        response = requests.post(url=url, json=subnet_data, headers=headers, timeout=180)
        logger.info(f"Subnet creation request sent to {url} with payload: {subnet_data}")
        response.raise_for_status()
        data = response.json()
        logger.info(f"Subnet creation API response: {data}")
        match data:
            case {"subnetId": str(subnet_id)} if subnet_id:
                with open("generated_subnet_id.txt", "w") as f:
                    f.write(subnet_id)
            case _:
                logger.error(f"Unexpected response from Subnet creation: {data}")
                raise AssertionError(f"Unexpected Subnet API response: {data}")
    except Exception as e:
        logger.exception(f"Exception during Subnet creation: {e}")
        raise

@then("the Subnet should be successfully created")
def verify_subnet_created():
    assert os.path.isfile("generated_subnet_id.txt"), "Subnet ID file not created"
