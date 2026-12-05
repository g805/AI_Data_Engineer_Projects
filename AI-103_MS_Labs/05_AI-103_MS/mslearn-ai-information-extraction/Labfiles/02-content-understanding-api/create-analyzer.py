from dotenv import load_dotenv
import os
import json
import requests
from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.core.credentials import AzureKeyCredential


def main():

    # Clear the console
    os.system('cls' if os.name == 'nt' else 'clear')

    try:

        # Get the business card schema
        with open("biz-card.json", "r") as file:
            schema_json = json.load(file)

        card_schema = json.dumps(schema_json)

        # Get config settings
        load_dotenv()
        ai_svc_endpoint = os.getenv('ENDPOINT')
        ai_svc_key = os.getenv('KEY')
        analyzer = os.getenv('ANALYZER_NAME')

        # Create the analyzer
        create_analyzer(card_schema, analyzer, ai_svc_endpoint, ai_svc_key)

        print("\n")

    except Exception as ex:
        print(ex)


def create_analyzer(schema, analyzer, endpoint, key):

    # Create a Content Understanding analyzer
    print(f"Creating {analyzer}")

    api_version = "2025-11-01"
    clean_endpoint = endpoint.rstrip('/')
    defaults_url = f"{clean_endpoint}/contentunderstanding/defaults?api-version={api_version}"

    headers = {
        "Ocp-Apim-Subscription-Key": key,
        "Content-Type": "application/json"
    }

    valid_deployments = {"gpt-5.4", "text-embedding-3-large"}

    model_deployments_patch = {
        "gpt-5.4": "gpt-5.4",
        "text-embedding-3-large": "text-embedding-3-large"
    }

    get_resp = requests.get(defaults_url, headers=headers)
    print(f"GET defaults status: {get_resp.status_code} | body: {get_resp.text}")

    if get_resp.status_code == 200:
        existing_deployments = get_resp.json().get("modelDeployments", {})
        for model_key, deployed_name in existing_deployments.items():
            if deployed_name not in valid_deployments:
                model_deployments_patch[model_key] = None

    patch_resp = requests.patch(
        defaults_url,
        headers=headers,
        json={"modelDeployments": model_deployments_patch}
    )
    print(f"PATCH defaults status: {patch_resp.status_code} | body: {patch_resp.text}")

    if patch_resp.status_code not in (200, 201):
        raise Exception(f"Failed to set model defaults: {patch_resp.status_code} - {patch_resp.text}")

    # Create the Content Understanding client
    client = ContentUnderstandingClient(
        endpoint=endpoint,
        credential=AzureKeyCredential(key)
    )

    # Parse the schema JSON into a ContentAnalyzer object
    analyzer_definition = json.loads(schema)

    # Create the analyzer using the SDK (long-running operation)
    poller = client.begin_create_analyzer(
        analyzer_id=analyzer,
        resource=analyzer_definition,
        allow_replace=True
    )

    # Wait for the operation to complete
    result = poller.result()
    print(f"Analyzer '{analyzer}' created successfully.")
    print(f"Status: {result['status'] if isinstance(result, dict) else 'Succeeded'}")


if __name__ == "__main__":
    main()