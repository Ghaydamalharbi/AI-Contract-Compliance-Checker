import os
from pathlib import Path

from dotenv import dotenv_values

# Locate the backend directory
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Read test database settings
test_env_path = BACKEND_DIR / ".env.test"

if not test_env_path.is_file():
    raise RuntimeError("Missing .env.test file")

test_config = dotenv_values(test_env_path)

# Prevent tests from using the production database
test_db_name = test_config.get("DB_NAME")

if test_db_name != "contract_compliance_test_db":
    raise RuntimeError(
        "Unsafe test database configuration. "
        "Expected contract_compliance_test_db."
    )

# Ensure all required settings are available
required_settings = [
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
]

for setting in required_settings:
    if not test_config.get(setting):
        raise RuntimeError(f"Missing test setting: {setting}")

# Apply test settings before importing the FastAPI application
for key in required_settings:
    os.environ[key] = test_config[key]