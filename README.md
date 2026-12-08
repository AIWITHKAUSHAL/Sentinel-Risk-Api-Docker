# SENTINEL risk API — Docker managed by Terraform

This project implements the assignment locally: FastAPI scores transactions,
Docker packages the service, and Terraform builds the image and manages the
container. No AWS account is needed for this task.

## Requirements and files

- Python 3.12, Docker Desktop/Engine running, and Terraform >= 1.5.
- `app/main.py`: validated transaction model, `GET /health`, `POST /score`.
- `app/requirements.txt`, `Dockerfile`, `.dockerignore`: pinned Python
  dependencies and a non-root container with a health check.
- `version.tf`, `provider.tf`, `variable.tf`, `terraform.tfvars`, `local.tf`,
  `main.tf`, `outputs.tf`: Terraform configuration separated by responsibility.
- `examples/`: one clean and two risky transactions.
- `scripts/check_api.py`: HTTP checks for examples, rules, boundaries, and errors.
- `scripts/demo.py`: full lifecycle, one-line app change, rebuild verification,
  and cleanup; writes actual command output into `evidence/`.
- `VIDEO_GUIDE.md`: recording sequence and explanation prompts.

## Scoring contract

`POST /score` takes JSON with `amount`, `customer_avg_90d`, `is_new_device`,
`distance_km`, `hour` (0–23), `failed_attempts`, and optional `account_age_days`.
The caller supplies the hour in its chosen transaction timezone and the distance
from the customer's usual location. R06 needs account age, so it is an additional
field, defaulting to 365 days when omitted.

| Code | Condition | Points |
| --- | --- | ---: |
| R01 | `is_new_device` is true | 20 |
| R02 | `distance_km > 500` | 20 |
| R03 | `0 <= hour < 6` | 10 |
| R04 | `failed_attempts >= 3` | 20 |
| R05 | `amount > 3 * customer_avg_90d` | 25 |
| R06 | `account_age_days < 7` | 15 |

The score is the sum capped at 100; all fired reason codes are returned in order,
including when their sum exceeds 100. With a zero average, any positive amount
fires R05, while a zero amount does not. Negative numbers, hours outside 0–23,
fractional integer fields, non-finite numeric amounts, and unknown fields are
rejected with HTTP 422. These are demonstration rules, not a trained risk model.

## 1. Run locally and open Swagger

From the repository root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r app/requirements.txt
cd app
uvicorn main:app --reload
```

Open <http://localhost:8000/docs> and try `/health` and `/score`.
Stop Uvicorn with Ctrl+C before Terraform uses the same port. Return to the root
with `cd ..`. You can run `python scripts/check_api.py` from a second terminal
at the root while Uvicorn is running.

## 2. Initialize, validate, plan, and apply

Docker Desktop must be running. On macOS/Linux, select the current Docker socket:

```sh
export DOCKER_HOST="$(docker context inspect --format '{{.Endpoints.docker.Host}}')"
terraform init
terraform fmt -recursive
terraform validate
terraform plan -out=initial.tfplan
terraform apply initial.tfplan
terraform output
```

`terraform.tfvars` defaults to `sentinel-risk-api-dev` and port 8000.
Both port variables must be integers in 1024–65535. `internal_port` also sets
Uvicorn's `PORT` environment variable and the health-check port. Docker publishes
only to `127.0.0.1`. The outputs give the container ID, API URL, Swagger URL, and
health URL. Terraform waits for the container's health check before completing.

## 3. Score three transactions

```sh
curl -sS http://localhost:8000/health
curl -sS http://localhost:8000/score -H 'Content-Type: application/json' --data-binary @examples/clean.json
curl -sS http://localhost:8000/score -H 'Content-Type: application/json' --data-binary @examples/risky-device.json
curl -sS http://localhost:8000/score -H 'Content-Type: application/json' --data-binary @examples/risky-account.json
python scripts/check_api.py
```

Expected `/score` responses:

```json
{"risk_score":0,"reason_codes":[]}
{"risk_score":55,"reason_codes":["R01","R03","R05"]}
{"risk_score":100,"reason_codes":["R01","R02","R03","R04","R05","R06"]}
```

If you change `external_port`, use that port in these URLs or pass the API URL to
`python scripts/check_api.py http://localhost:YOUR_PORT`.

## 4. Demonstrate one-line rebuild

```sh
docker image inspect sentinel-risk-api:dev --format '{{.Id}}'
```

Change only the `APP_VERSION` line in `app/main.py`, for example from `1.0.0` to
`1.0.1` (or increment the current patch version). Then run:

```sh
terraform plan -out=rebuild.tfplan
terraform apply rebuild.tfplan
docker image inspect sentinel-risk-api:dev --format '{{.Id}}'
curl -sS http://localhost:8000/health
python scripts/check_api.py
terraform plan
```

The app hash changes, which replaces `docker_image.sentinel`; the container's
`image` references the new image ID, which replaces the container. The new image
ID and `/health` version prove the source change reached the running container.
Build caching may reuse dependency layers. A final plan should show no changes.

The hash includes sorted app file paths and their contents, the Dockerfile, and
`.dockerignore`. Adding, deleting, or renaming an app file also triggers a rebuild.
Python bytecode and local virtual environments are excluded from both hashing
and the Docker build context.

## 5. Finish with destroy

```sh
terraform destroy
terraform state list
docker ps -a --filter name=sentinel-risk-api-dev
```

Approve Terraform's destroy prompt. The container and managed image are removed
(`keep_locally = false`); base-image layers and Docker's build cache can remain.
Do not create or remove this project's container with `docker run` or `docker rm`:
Terraform owns its lifecycle.

## Automated evidence run

After installing local dependencies and stopping local Uvicorn:

```sh
python scripts/demo.py
```

This runs init, fmt, validate, invalid-port checks, plan/apply, API checks,
an idempotency check, a one-line version increment, a second plan/apply, API
checks again, and destroy. It saves logs and before/after image IDs, hashes,
and container IDs to `evidence/`. It attempts destroy in a `finally` block even
if verification fails. It intentionally leaves the one-line version increment
in the source. Its plan applications and destroy are noninteractive; run the
manual commands instead if you want to show approval prompts in your video.

Keep `.terraform.lock.hcl` with the submission to record provider versions and
checksums. Do not submit `.venv/`, `.terraform/`, Terraform state, or binary plan
files. Evidence logs supplement the required recorded video; record and submit
your own explanation using `VIDEO_GUIDE.md`.

References: [Docker provider](https://registry.terraform.io/providers/kreuzwerker/docker/latest/docs),
[docker_image](https://registry.terraform.io/providers/kreuzwerker/docker/latest/docs/resources/image),
[FastAPI manual server startup](https://fastapi.tiangolo.com/deployment/manually/).
