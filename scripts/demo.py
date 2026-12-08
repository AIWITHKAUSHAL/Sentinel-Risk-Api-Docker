"""Run the assignment lifecycle, save evidence, and always attempt Terraform cleanup."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"


def run(command, log_name, *, check=True):
    print("\n$ " + " ".join(command), flush=True)
    with (EVIDENCE / log_name).open("w") as log:
        process = subprocess.Popen(
            command, cwd=ROOT, env=os.environ, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True,
        )
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
        returncode = process.wait()
    if check and returncode:
        raise subprocess.CalledProcessError(returncode, command)
    return returncode


def state_resources():
    state = json.loads(subprocess.check_output(["terraform", "show", "-json"], cwd=ROOT))
    return {
        resource["address"]: resource["values"]
        for resource in state.get("values", {}).get("root_module", {}).get("resources", [])
    }


def snapshot():
    resources = state_resources()
    image = resources["docker_image.sentinel"]
    container = resources["docker_container.sentinel"]
    return {"image_id": image["image_id"], "triggers": image["triggers"], "container_id": container["id"]}


def main():
    EVIDENCE.mkdir(exist_ok=True)
    os.environ["TF_IN_AUTOMATION"] = "1"
    # The active Docker context handles Docker Desktop's macOS socket correctly.
    if not os.environ.get("DOCKER_HOST"):
        os.environ["DOCKER_HOST"] = subprocess.check_output(
            ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
            text=True,
        ).strip()

    initialized = False
    try:
        run(["terraform", "init", "-input=false", "-no-color"], "01-init.log")
        initialized = True
        run(["terraform", "fmt", "-recursive"], "02-fmt.log")
        run(["terraform", "validate", "-no-color"], "03-validate.log")
        for value in ("1023", "65536", "8000.5"):
            code = run(
                ["terraform", "plan", "-input=false", "-no-color", "-var", f"external_port={value}"],
                f"04-invalid-port-{value}.log", check=False,
            )
            if code == 0:
                raise AssertionError(f"Invalid external port was accepted: {value}")
            if "external_port must be an integer" not in (EVIDENCE / f"04-invalid-port-{value}.log").read_text():
                raise AssertionError("Port check failed for an unexpected reason")

        run(["terraform", "plan", "-input=false", "-no-color", "-out=evidence/initial.tfplan"], "05-plan.log")
        run(["terraform", "apply", "-input=false", "-no-color", "evidence/initial.tfplan"], "06-apply.log")
        base_url = subprocess.check_output(["terraform", "output", "-raw", "api_url"], cwd=ROOT, text=True).strip()
        run([sys.executable, "scripts/check_api.py", base_url], "07-score.log")
        before = snapshot()
        (EVIDENCE / "08-before.json").write_text(json.dumps(before, indent=2) + "\n")
        # Detailed exit code 0 proves the initial apply is idempotent.
        run(["terraform", "plan", "-input=false", "-no-color", "-detailed-exitcode"], "09-no-changes.log")

        app_file = ROOT / "app/main.py"
        source = app_file.read_text()
        version = re.search(r'^APP_VERSION = "(\d+)\.(\d+)\.(\d+)"$', source, re.MULTILINE)
        if not version:
            raise AssertionError("APP_VERSION line was not found")
        major, minor, patch = map(int, version.groups())
        new_version = f"{major}.{minor}.{patch + 1}"
        app_file.write_text(source.replace(version.group(0), f'APP_VERSION = "{new_version}"', 1))
        (EVIDENCE / "10-one-line-change.txt").write_text(
            f'- {version.group(0)}\n+ APP_VERSION = "{new_version}"\n'
        )
        run(["terraform", "plan", "-input=false", "-no-color", "-out=evidence/rebuild.tfplan"], "11-rebuild-plan.log")
        run(["terraform", "apply", "-input=false", "-no-color", "evidence/rebuild.tfplan"], "12-rebuild-apply.log")
        run([sys.executable, "scripts/check_api.py", base_url], "13-score-after-rebuild.log")
        after = snapshot()
        (EVIDENCE / "14-after.json").write_text(json.dumps(after, indent=2) + "\n")
        assert before["triggers"]["app"] != after["triggers"]["app"], "App hash did not change"
        assert before["image_id"] != after["image_id"], "Image was not rebuilt"
        assert before["container_id"] != after["container_id"], "Container was not replaced"
        run(["terraform", "plan", "-input=false", "-no-color", "-detailed-exitcode"], "15-no-changes-after-rebuild.log")
        print("\nPASS: source hash, image ID, and container ID all changed.", flush=True)
    finally:
        if initialized:
            run(["terraform", "destroy", "-auto-approve", "-input=false", "-no-color"], "16-destroy.log")
            remaining = state_resources()
            assert not remaining, f"Managed resources remain: {list(remaining)}"
            (EVIDENCE / "17-cleanup.json").write_text(json.dumps({"remaining_resources": list(remaining)}, indent=2) + "\n")
            print("PASS: Terraform state contains no managed resources.", flush=True)


if __name__ == "__main__":
    main()
