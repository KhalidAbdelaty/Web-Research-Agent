import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("OLOSTEP_API_KEY")
if not API_KEY:
    raise EnvironmentError("OLOSTEP_API_KEY is not set. Copy .env.example to .env and add your key.")
API_URL = "https://api.olostep.com/v1"


def create_monitor(query: str, frequency: str, email: str, output_schema: dict = None) -> dict:
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "query": query,
        "frequency": frequency,
        "email": email,
    }

    if output_schema:
        payload["output_schema"] = output_schema

    response = requests.post(f"{API_URL}/monitors", headers=headers, json=payload, timeout=30)
    response.raise_for_status()
    return response.json()


def list_monitors() -> dict:
    headers = {"Authorization": f"Bearer {API_KEY}"}
    response = requests.get(f"{API_URL}/monitors", headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()


def get_monitor_events(monitor_id: str, limit: int = 10) -> dict:
    headers = {"Authorization": f"Bearer {API_KEY}"}
    response = requests.get(
        f"{API_URL}/monitors/{monitor_id}/events?limit={limit}",
        headers=headers,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def pause_monitor(monitor_id: str) -> dict:
    headers = {"Authorization": f"Bearer {API_KEY}"}
    response = requests.post(f"{API_URL}/monitors/{monitor_id}/pause", headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()


def delete_monitor(monitor_id: str) -> dict:
    headers = {"Authorization": f"Bearer {API_KEY}"}
    response = requests.delete(f"{API_URL}/monitors/{monitor_id}", headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    # Example: monitor the CrewAI changelog page for updates
    MONITOR_QUERY = (
        "Watch https://docs.crewai.com/en/changelog for new version releases. "
        "Detect only newly added version entries versus the previous checkpoint."
    )

    changelog_schema = {
        "type": "object",
        "properties": {
            "version": {"type": "string"},
            "release_date": {"type": "string"},
            "summary": {"type": "string"},
        },
        "required": ["version"],
    }

    print("Creating monitor...")
    monitor = create_monitor(
        query=MONITOR_QUERY,
        frequency="every day at 9am",
        email="your-email@example.com",
        output_schema=changelog_schema,
    )
    print(json.dumps(monitor, indent=2))

    if "id" in monitor:
        monitor_id = monitor["id"]
        print(f"\nMonitor created: {monitor_id}")

        print("\nListing all monitors...")
        all_monitors = list_monitors()
        print(f"Total monitors: {all_monitors.get('count', 0)}")

        print(f"\nDeleting monitor {monitor_id} (cleanup)...")
        delete_result = delete_monitor(monitor_id)
        print(json.dumps(delete_result, indent=2))
