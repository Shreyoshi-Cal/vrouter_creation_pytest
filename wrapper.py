import json
import logging
import os
import subprocess
from time import time
from dotenv import load_dotenv
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Set project path
project_root = os.path.dirname(os.path.abspath(__file__))
os.chdir(project_root)


def dump_debug_headers():
    """Dump request headers to help debug API calls."""
    headers = {
        "X-Tenantid": os.getenv("X-Tenantid", "tata"),
        "organization-name": os.getenv("organization_name", "caltestorg"),
        "autoDiscovery": os.getenv("auto_discovery", "False"),
        "accept": "application/json",
        "Content-Type": "application/json",
    }

    logger.info(f"[headers] Using headers for request:\n{json.dumps(headers, indent=2)}")
    with open("request_headers.json", "w") as hf:
        json.dump(headers, hf, indent=2)
    return headers


def validate_critical_env():
    required_env_vars = ["X-Tenantid", "organization_name"]
    for var in required_env_vars:
        value = os.getenv(var)
        if not value:
            logger.warning(f"[env-check] Environment variable {var} is not set!")


def select_test_file_for_feature(feature_path: str) -> str:
    feature_lower = feature_path.lower()
    if feature_lower.endswith("create_vpc.feature"):
        return "tests/test_vpc_creation.py"
    if feature_lower.endswith("create_subnet.feature"):
        return "tests/test_subnet_creation.py"
    raise ValueError(f"No test file mapped for feature: {feature_path}")


def run_pytest_bdd(feature_path: str, data_file_arg: str):
    logger.info(f"[run_pytest_bdd] Running pytest with: feature={feature_path}, data={data_file_arg}")

    abs_feature_path = os.path.abspath(feature_path)
    abs_data_path = os.path.abspath(data_file_arg)

    if not os.path.exists(abs_feature_path):
        logger.error(f"[run_pytest_bdd] Feature file missing: {abs_feature_path}")
        raise FileNotFoundError(f"Feature file not found: {abs_feature_path}")
    if not os.path.exists(abs_data_path):
        logger.error(f"[run_pytest_bdd] Data file missing: {abs_data_path}")
        raise FileNotFoundError(f"Data file not found: {abs_data_path}")

    env = os.environ.copy()
    env["TEST_DATA_FILE"] = abs_data_path
    test_file = select_test_file_for_feature(feature_path)

    cmd = ["pytest", test_file, "--disable-warnings", "-v"]
    logger.info(f"[run_pytest_bdd] Executing command: {' '.join(cmd)}")

    result = subprocess.run(cmd, capture_output=True, text=True, env=env)

    logger.info("[run_pytest_bdd] PYTEST STDOUT:\n" + result.stdout)
    logger.info("[run_pytest_bdd] PYTEST STDERR:\n" + result.stderr)

    if result.returncode != 0:
        logger.warning("[run_pytest_bdd] One or more tests failed.")
        raise RuntimeError(f"Test failed: {feature_path}")


def write_single_json(filename, obj):
    """Overwrite file with a single JSON object."""
    with open(filename, "w") as f:
        json.dump(obj, f, indent=2)


def main():
    logger.info("[main] Starting wrapper.py execution")

    env_file = os.path.join("configs", "qa.env")
    if os.path.exists(env_file):
        load_dotenv(env_file)
        logger.info(f"[main] Loaded env file: {env_file}")
    else:
        logger.warning(f"[main] Env file not found at {env_file}")

    validate_critical_env()
    dump_debug_headers()

    input_file = "input.json"
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"[main] Missing input file: {input_file}")

    with open(input_file) as f:
        vpcs = json.load(f)

    logger.info(f"[main] Processing {len(vpcs)} VPC(s)")

    for idx, vpc in enumerate(vpcs):
        logger.info(f"[main] Processing VPC index {idx}")

        vpc_data = vpc.copy()
        vpc_data.pop("workloadsubnets", None)
        vpc_data.pop("tenantID", None)
        vpc_data.pop("organization-name", None)
        if "tags" not in vpc_data:
            vpc_data["tags"] = {}

        vpc_data_path = "vpc_data.json"
        write_single_json(vpc_data_path, vpc_data)  # overwrite with single object

        os.environ["CURRENT_VPC_IDX"] = str(idx)

        run_pytest_bdd("features/create_vpc.feature", vpc_data_path)

        vpc_id_file = "generated_vpc_id.txt"
        if not os.path.exists(vpc_id_file):
            logger.error(f"[main] Missing generated VPC ID file: {vpc_id_file}")
            continue

        with open(vpc_id_file) as vidf:
            vpc_id = vidf.read().strip()
        logger.info(f"[main] Created VPC ID: {vpc_id}")

        # Subnets
        for subidx, subnet in enumerate(vpc.get("workloadsubnets", [])):
            cidr = subnet.get("subnetCidr")
            logger.info(f"[main] Starting subnet creation idx={subidx} vpcId={vpc_id} cidr={cidr}")

            subnet_data = subnet.copy()
            subnet_data["vpcId"] = vpc_id
            subnet_data.pop("tenantID", None)
            subnet_data.pop("organization-name", None)

            subnet_data_path = "subnet_data.json"
            write_single_json(subnet_data_path, subnet_data)  # overwrite with single object

            try:
                run_pytest_bdd("features/create_subnet.feature", subnet_data_path)
            except Exception as e:
                logger.error(f"[main] Subnet creation attempt failed idx={subidx} vpcId={vpc_id} cidr={cidr} error={e}")
                continue

            sid_file = "generated_subnet_id.txt"
            if os.path.exists(sid_file):
                with open(sid_file) as sidf:
                    subnet_id = sidf.read().strip()
                logger.info(f"[main] Subnet created idx={subidx} vpcId={vpc_id} cidr={cidr} subnetId={subnet_id}")
            else:
        # This is the case hitting you today when the server times out
                logger.error(f"[main] Subnet ID file missing after test idx={subidx} vpcId={vpc_id} cidr={cidr} path={sid_file}")
        # Optional fallback check here as well


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.exception(f"[wrapper.py] Execution failed: {e}")





'''import json
import logging
import os
import subprocess
from time import time
from dotenv import load_dotenv
from pathlib import Path  # <<< CHANGED >>>

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Set project path
project_root = os.path.dirname(os.path.abspath(__file__))
os.chdir(project_root)


def dump_debug_headers():
    """Dump request headers to help debug API calls."""
    headers = {
        "X-Tenantid": os.getenv("X-Tenantid", "tata"),
        "organization-name": os.getenv("organization_name", "caltestorg"),
        "autoDiscovery": os.getenv("auto_discovery", "False"),
        "accept": "application/json",
        "Content-Type": "application/json",
    }

    logger.info(f"[headers] Using headers for request:\n{json.dumps(headers, indent=2)}")
    with open("request_headers.json", "w") as hf:
        json.dump(headers, hf, indent=2)
    return headers


def validate_critical_env():
    required_env_vars = ["X-Tenantid", "organization_name"]
    for var in required_env_vars:
        value = os.getenv(var)
        if not value:
            logger.warning(f"[env-check] Environment variable {var} is not set!")


def select_test_file_for_feature(feature_path: str) -> str:
    feature_lower = feature_path.lower()
    if feature_lower.endswith("create_vpc.feature"):
        return "tests/test_vpc_creation.py"
    if feature_lower.endswith("create_subnet.feature"):
        return "tests/test_subnet_creation.py"
    raise ValueError(f"No test file mapped for feature: {feature_path}")


def run_pytest_bdd(feature_path: str, data_file_arg: str):
    logger.info(f"[run_pytest_bdd] Running pytest with: feature={feature_path}, data={data_file_arg}")

    abs_feature_path = os.path.abspath(feature_path)
    abs_data_path = os.path.abspath(data_file_arg)

    if not os.path.exists(abs_feature_path):
        logger.error(f"[run_pytest_bdd] Feature file missing: {abs_feature_path}")
        raise FileNotFoundError(f"Feature file not found: {abs_feature_path}")
    if not os.path.exists(abs_data_path):
        logger.error(f"[run_pytest_bdd] Data file missing: {abs_data_path}")
        raise FileNotFoundError(f"Data file not found: {abs_data_path}")

    env = os.environ.copy()
    env["TEST_DATA_FILE"] = abs_data_path
    test_file = select_test_file_for_feature(feature_path)

    cmd = ["pytest", test_file, "--disable-warnings", "-v"]
    logger.info(f"[run_pytest_bdd] Executing command: {' '.join(cmd)}")

    result = subprocess.run(cmd, capture_output=True, text=True, env=env)

    logger.info("[run_pytest_bdd] PYTEST STDOUT:\n" + result.stdout)
    logger.info("[run_pytest_bdd] PYTEST STDERR:\n" + result.stderr)

    if result.returncode != 0:
        logger.warning("[run_pytest_bdd] One or more tests failed.")
        raise RuntimeError(f"Test failed: {feature_path}")


# <<< CHANGED >>> — helper to append to JSON
def append_json(filename, new_data):
    path = Path(filename)
    if path.exists():
        with open(filename, "r") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = []
    else:
        data = []
    if not isinstance(data, list):
        data = [data]
    data.append(new_data)
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)


def main():
    logger.info("[main] Starting wrapper.py execution")

    env_file = os.path.join("configs", "qa.env")
    if os.path.exists(env_file):
        load_dotenv(env_file)
        logger.info(f"[main] Loaded env file: {env_file}")
    else:
        logger.warning(f"[main] Env file not found at {env_file}")

    validate_critical_env()
    dump_debug_headers()

    input_file = "input.json"
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"[main] Missing input file: {input_file}")

    with open(input_file) as f:
        vpcs = json.load(f)

    logger.info(f"[main] Processing {len(vpcs)} VPC(s)")

    for idx, vpc in enumerate(vpcs):
        logger.info(f"[main] Processing VPC index {idx}")

        vpc_data = vpc.copy()
        vpc_data.pop("workloadsubnets", None)
        vpc_data.pop("tenantID", None)
        vpc_data.pop("organization-name", None)
        if "tags" not in vpc_data:
            vpc_data["tags"] = {}

        vpc_data_path = "vpc_data.json"
        append_json(vpc_data_path, vpc_data)  # <<< CHANGED >>>

        os.environ["CURRENT_VPC_IDX"] = str(idx)

        run_pytest_bdd("features/create_vpc.feature", vpc_data_path)

        vpc_id_file = "generated_vpc_id.txt"
        if not os.path.exists(vpc_id_file):
            logger.error(f"[main] Missing generated VPC ID file: {vpc_id_file}")
            continue

        # <<< CHANGED >>> append mode for txt
        with open(vpc_id_file, "a") as vidf:
            vidf.write(f"{vpc.get('vpcName', 'unknown')}-{time()}\n")

        with open(vpc_id_file) as vidf:
            vpc_id = vidf.readlines()[-1].strip()
        logger.info(f"[main] Created VPC ID: {vpc_id}")

        for subidx, subnet in enumerate(vpc.get("workloadsubnets", [])):
            cidr = subnet.get("subnetCidr")
            logger.info(f"[main] Starting subnet creation idx={subidx} vpcId={vpc_id} cidr={cidr}")

            subnet_data = subnet.copy()
            subnet_data["vpcId"] = vpc_id
            subnet_data.pop("tenantID", None)
            subnet_data.pop("organization-name", None)

            subnet_data_path = "subnet_data.json"
            append_json(subnet_data_path, subnet_data)  # <<< CHANGED >>>

            try:
                run_pytest_bdd("features/create_subnet.feature", subnet_data_path)
            except Exception as e:
                logger.error(f"[main] Subnet creation attempt failed idx={subidx} vpcId={vpc_id} cidr={cidr} error={e}")
                continue

            sid_file = "generated_subnet_id.txt"
            if os.path.exists(sid_file):
                # <<< CHANGED >>> append mode for txt
                with open(sid_file, "a") as sidf:
                    sidf.write(f"{cidr}-{time()}\n")
                with open(sid_file) as sidf:
                    subnet_id = sidf.readlines()[-1].strip()
                logger.info(f"[main] Subnet created idx={subidx} vpcId={vpc_id} cidr={cidr} subnetId={subnet_id}")
            else:
                logger.error(f"[main] Subnet ID file missing after test idx={subidx} vpcId={vpc_id} cidr={cidr} path={sid_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.exception(f"[wrapper.py] Execution failed: {e}")'''





'''import json
import logging
import os
import subprocess
from time import time
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Set project path
project_root = os.path.dirname(os.path.abspath(__file__))
os.chdir(project_root)


def dump_debug_headers():
    """Dump request headers to help debug API calls."""
    # Keep header names consistent across wrapper and tests.
    # Note: Many stacks treat header names as case-insensitive, but some middleware may not.
    headers = {
        "X-Tenantid": os.getenv("X-Tenantid", "tata"),
        "organization-name": os.getenv("organization_name", "caltestorg"),
        "autoDiscovery": os.getenv("auto_discovery", "False"),
        "accept": "application/json",
        "Content-Type": "application/json",
    }

    logger.info(f"[headers] Using headers for request:\n{json.dumps(headers, indent=2)}")
    with open("request_headers.json", "w") as hf:
        json.dump(headers, hf, indent=2)
    return headers


def validate_critical_env():
    required_env_vars = ["X-Tenantid", "organization_name"]
    for var in required_env_vars:
        value = os.getenv(var)
        if not value:
            logger.warning(f"[env-check] Environment variable {var} is not set!")


def select_test_file_for_feature(feature_path: str) -> str:
    """
    Return the appropriate pytest file for a given feature file.
    Ensures subnet scenarios do not reuse VPC tests.
    """
    feature_lower = feature_path.lower()
    if feature_lower.endswith("create_vpc.feature"):
        return "tests/test_vpc_creation.py"
    if feature_lower.endswith("create_subnet.feature"):
        # IMPORTANT: point to your subnet test module so it hits the subnet endpoint/schema
        return "tests/test_subnet_creation.py"
    # Fallback: allow explicit mapping as needed
    # Add more elif branches here for additional features
    raise ValueError(f"No test file mapped for feature: {feature_path}")


def run_pytest_bdd(feature_path: str, data_file_arg: str):
    logger.info(f"[run_pytest_bdd] Running pytest with: feature={feature_path}, data={data_file_arg}")

    abs_feature_path = os.path.abspath(feature_path)
    abs_data_path = os.path.abspath(data_file_arg)

    if not os.path.exists(abs_feature_path):
        logger.error(f"[run_pytest_bdd] Feature file missing: {abs_feature_path}")
        raise FileNotFoundError(f"Feature file not found: {abs_feature_path}")
    if not os.path.exists(abs_data_path):
        logger.error(f"[run_pytest_bdd] Data file missing: {abs_data_path}")
        raise FileNotFoundError(f"Data file not found: {abs_data_path}")

    # Export data file path for the test to consume
    env = os.environ.copy()
    env["TEST_DATA_FILE"] = abs_data_path

    # Select the correct test file for this feature
    test_file = select_test_file_for_feature(feature_path)

    # Run pytest
    cmd = ["pytest", test_file, "--disable-warnings", "-v"]
    logger.info(f"[run_pytest_bdd] Executing command: {' '.join(cmd)}")

    result = subprocess.run(cmd, capture_output=True, text=True, env=env)

    logger.info("[run_pytest_bdd] PYTEST STDOUT:\n" + result.stdout)
    logger.info("[run_pytest_bdd] PYTEST STDERR:\n" + result.stderr)

    if result.returncode != 0:
        logger.warning("[run_pytest_bdd] One or more tests failed.")
        raise RuntimeError(f"Test failed: {feature_path}")


def main():
    logger.info("[main] Starting wrapper.py execution")

    # Load environment
    env_file = os.path.join("configs", "qa.env")
    if os.path.exists(env_file):
        load_dotenv(env_file)
        logger.info(f"[main] Loaded env file: {env_file}")
    else:
        logger.warning(f"[main] Env file not found at {env_file}")

    validate_critical_env()
    dump_debug_headers()

    # Read input.json
    input_file = "input.json"
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"[main] Missing input file: {input_file}")

    with open(input_file) as f:
        vpcs = json.load(f)

    logger.info(f"[main] Processing {len(vpcs)} VPC(s)")

    for idx, vpc in enumerate(vpcs):
        logger.info(f"[main] Processing VPC index {idx}")

        # Prepare VPC payload
        vpc_data = vpc.copy()
        vpc_data.pop("workloadsubnets", None)
        vpc_data.pop("tenantID", None)
        vpc_data.pop("organization-name", None)
        if "tags" not in vpc_data:
            vpc_data["tags"] = {}

        vpc_data_path = "vpc_data.json"
        with open(vpc_data_path, "w") as vf:
            json.dump(vpc_data, vf, indent=2)

        os.environ["CURRENT_VPC_IDX"] = str(idx)

        # Run VPC creation feature
        run_pytest_bdd("features/create_vpc.feature", vpc_data_path)

        # Read generated VPC ID (written by the VPC test)
        vpc_id_file = "generated_vpc_id.txt"
        if not os.path.exists(vpc_id_file):
            logger.error(f"[main] Missing generated VPC ID file: {vpc_id_file}")
            continue

        with open(vpc_id_file) as vidf:
            vpc_id = vidf.read().strip()
        logger.info(f"[main] Created VPC ID: {vpc_id}")

        # Subnets
        for subidx, subnet in enumerate(vpc.get("workloadsubnets", [])):
            cidr = subnet.get("subnetCidr")
            logger.info(f"[main] Starting subnet creation idx={subidx} vpcId={vpc_id} cidr={cidr}")

            subnet_data = subnet.copy()
            subnet_data["vpcId"] = vpc_id
            subnet_data.pop("tenantID", None)
            subnet_data.pop("organization-name", None)

            subnet_data_path = "subnet_data.json"
            with open(subnet_data_path, "w") as sf:
                json.dump(subnet_data, sf, indent=2)

            try:
                run_pytest_bdd("features/create_subnet.feature", subnet_data_path)
            except Exception as e:
        # Important: log failure with full context
                logger.error(f"[main] Subnet creation attempt failed idx={subidx} vpcId={vpc_id} cidr={cidr} error={e}")
        # Optional: if you can, call a helper to verify existence and log it
        # existing = maybe_check_subnet_in_aws(vpc_id, cidr)
        # if existing: logger.info(f"[main] Subnet exists despite API failure idx={subidx} vpcId={vpc_id} cidr={cidr} subnetId={existing}")
                continue

    # If pytest returned 0, attempt to read the file
            sid_file = "generated_subnet_id.txt"
            if os.path.exists(sid_file):
                with open(sid_file) as sidf:
                    subnet_id = sidf.read().strip()
                logger.info(f"[main] Subnet created idx={subidx} vpcId={vpc_id} cidr={cidr} subnetId={subnet_id}")
            else:
        # This is the case hitting you today when the server times out
                logger.error(f"[main] Subnet ID file missing after test idx={subidx} vpcId={vpc_id} cidr={cidr} path={sid_file}")
        # Optional fallback check here as well

        


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.exception(f"[wrapper.py] Execution failed: {e}")'''






'''import json
import logging
import os
import subprocess
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

# Set project path
project_root = os.path.dirname(os.path.abspath(__file__))
os.chdir(project_root)

def dump_debug_headers():
    """Dump request headers to help debug 404s."""
    headers = {
        "X-Tenantid": os.getenv("X-Tenantid", "tata"),
        "organization-name": os.getenv("organization_name", "caltestorg"),
        "autoDiscovery": os.getenv("auto_discovery", "false"),
        "accept": "application/json",
        "Content-Type": "application/json"
    }

    logger.info(f"[headers] Using headers for request:\n{json.dumps(headers, indent=2)}")
    with open("request_headers.json", "w") as hf:
        json.dump(headers, hf, indent=2)
    return headers

def validate_critical_env():
    required_env_vars = ["X-Tenantid", "organization_name"]
    for var in required_env_vars:
        value = os.getenv(var)
        if not value:
            logger.warning(f"[env-check] Environment variable {var} is not set!")

def run_pytest_bdd(feature_path, data_file_arg):
    logger.info(f"[run_pytest_bdd] Running pytest with: feature={feature_path}, data={data_file_arg}")

    abs_feature_path = os.path.abspath(feature_path)
    abs_data_path = os.path.abspath(data_file_arg)

    if not os.path.exists(abs_feature_path):
        logger.error(f"[run_pytest_bdd] Feature file missing: {abs_feature_path}")
        raise FileNotFoundError(f"Feature file not found: {abs_feature_path}")
    if not os.path.exists(abs_data_path):
        logger.error(f"[run_pytest_bdd] Data file missing: {abs_data_path}")
        raise FileNotFoundError(f"Data file not found: {abs_data_path}")

    env = os.environ.copy()
    env['TEST_DATA_FILE'] = abs_data_path

    # Run pytest
    cmd = ["pytest", "tests/test_vpc_creation.py", "--disable-warnings", "-v"]
    logger.info(f"[run_pytest_bdd] Executing command: {' '.join(cmd)}")

    result = subprocess.run(cmd, capture_output=True, text=True, env=env)

    logger.info('[run_pytest_bdd] PYTEST STDOUT:\n' + result.stdout)
    logger.info('[run_pytest_bdd] PYTEST STDERR:\n' + result.stderr)

    if result.returncode != 0:
        logger.warning("[run_pytest_bdd] One or more tests failed.")
        raise RuntimeError(f"Test failed: {feature_path}")

def main():
    logger.info("[main] Starting wrapper.py execution")

    # Load environment
    env_file = os.path.join("configs", "qa.env")
    if os.path.exists(env_file):
        load_dotenv(env_file)
        logger.info(f"[main] Loaded env file: {env_file}")
    else:
        logger.warning(f"[main] Env file not found at {env_file}")

    validate_critical_env()
    dump_debug_headers()

    # Read input.json
    input_file = "input.json"
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"[main] Missing input file: {input_file}")

    with open(input_file) as f:
        vpcs = json.load(f)

    logger.info(f"[main] Processing {len(vpcs)} VPC(s)")

    for idx, vpc in enumerate(vpcs):
        logger.info(f"[main] Processing VPC index {idx}")
        vpc_data = vpc.copy()
        vpc_data.pop("workloadsubnets", None)
        vpc_data.pop("tenantID", None)
        vpc_data.pop("organization-name", None)
        if "tags" not in vpc_data:
            vpc_data["tags"] = {}

        vpc_data_path = "vpc_data.json"
        with open(vpc_data_path, "w") as vf:
            json.dump(vpc_data, vf, indent=2)

        os.environ["CURRENT_VPC_IDX"] = str(idx)
        run_pytest_bdd("features/create_vpc.feature", vpc_data_path)

        vpc_id_file = "generated_vpc_id.txt"
        if not os.path.exists(vpc_id_file):
            logger.error(f"[main] Missing generated VPC ID file: {vpc_id_file}")
            continue

        with open(vpc_id_file) as vidf:
            vpc_id = vidf.read().strip()
        logger.info(f"[main] Created VPC ID: {vpc_id}")

        # Subnets
        for subidx, subnet in enumerate(vpc.get("workloadsubnets", [])):
            logger.info(f"[main] Processing subnet index {subidx} of VPC {vpc_id}")
            subnet_data = subnet.copy()
            subnet_data["vpcId"] = vpc_id
            subnet_data.pop("tenantID", None)
            subnet_data.pop("organization-name", None)
            

            subnet_data_path = "subnet_data.json"
            with open(subnet_data_path, "w") as sf:
                json.dump(subnet_data, sf, indent=2)

            run_pytest_bdd("features/create_subnet.feature", subnet_data_path)

            sid_file = "generated_subnet_id.txt"
            if os.path.exists(sid_file):
                with open(sid_file) as sidf:
                    subnet_id = sidf.read().strip()
                logger.info(f"[main] Created Subnet ID: {subnet_id}")
            else:
                logger.error(f"[main] Subnet ID file missing: {sid_file}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.exception(f"[wrapper.py] Execution failed: {e}")
'''