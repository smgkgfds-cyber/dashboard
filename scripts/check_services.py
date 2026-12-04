
import json
import subprocess
from datetime import datetime
from pathlib import Path


SERVICES = ["db", "airflow", "rustfs", "grafana"]

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_container_state(service):
    result = subprocess.run(
        ["docker", "compose", "ps", "-a", "-q", service],
        capture_output=True,
        text=True,
        check=True,
        cwd=PROJECT_ROOT,
    )

    container_id = result.stdout.strip()

    if not container_id:
        return {
            "service": service,
            "status": "not_created",
            "health": "unknown",
        }

    inspect = subprocess.run(
        [
            "docker",
            "inspect",
            container_id,
            "--format",
            "{{json .State}}",
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=PROJECT_ROOT,
    )

    state = json.loads(inspect.stdout)

    health = state.get("Health", {})

    return {
        "service": service,
        "status": state.get("Status", "unknown"),
        "health": health.get("Status", "not_configured"),
    }


def main():
    results = []

    for service in SERVICES:
        try:
            state = get_container_state(service)

        except (
            subprocess.CalledProcessError,
            json.JSONDecodeError,
        ) as error:
            state = {
                "service": service,
                "status": "error",
                "health": "unknown",
                "details": str(error),
            }

        results.append(state)

    report = {
        "checked_at": datetime.now().isoformat(
            timespec="seconds"
        ),
        "services": results,
    }

    output_dir = PROJECT_ROOT / "monitoring" / "reports"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "service_status.json"

    output_file.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    for item in results:
        print(
            item["service"],
            "|",
            item["status"],
            "|",
            item["health"],
        )

    running_count = sum(
        1 for item in results
        if item["status"] == "running"
    )

    total_count = len(results)

    print(
        f"\nРаботающих сервисов: "
        f"{running_count} из {total_count}"
    )

    print("\nОтчет сохранен:", output_file)


if __name__ == "__main__":
    main()
