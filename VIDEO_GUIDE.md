# Suggested 5–7 minute recording

Record your screen and explain the implementation in your own words. Show the
commands actually completing and keep text large enough to read. The script is
a guide; the submitted video must be your recording.

1. **Objective and files (30 seconds).** Explain that this is a local SENTINEL
   transaction-risk API packaged in Docker, with the image and container managed
   by Terraform. Show the folder and the named Terraform files.
2. **API and rules (60 seconds).** Show `Transaction`, `/health`, and `/score` in
   `app/main.py`. Explain all six rule conditions and weights, the 100-point cap,
   validation, and why `account_age_days` is needed for R06.
3. **Local run (30 seconds).** Activate `.venv`, `cd app`, and run exactly
   `uvicorn main:app --reload`. Open `/docs`, expand `/score`, and show the request
   schema. Stop the server and return to the project root.
4. **Docker and Terraform (60 seconds).** Show the requirements and Dockerfile.
   Explain the non-root user, health check, port binding, provider version,
   variables and external-port validation, locals, outputs, and the image-to-
   container dependency. Explain how hashes detect source changes.
5. **Initial deployment (60–90 seconds).** Show Docker Desktop running, then run
   `terraform init`, `terraform fmt -recursive`, `terraform validate`,
   `terraform plan -out=initial.tfplan`, and `terraform apply initial.tfplan`.
   Show all four outputs and open the Docker-hosted Swagger UI.
6. **Transactions (45 seconds).** Run the three curl commands from the README.
   Explain clean = 0/no codes, risky device = 55/R01,R03,R05, and risky account =
   100/all six codes. Explain why the last score is capped despite 110 raw points.
7. **Rebuild (60 seconds).** Show the original image ID. Increment only
   `APP_VERSION`, show the plan's changed hash and resource replacements, and
   apply it. Show the new image ID and `/health` version. Show a no-change plan.
8. **Cleanup (30 seconds).** Run `terraform destroy`, approve it, and show
   `terraform state list` is empty and the container no longer appears in
   `docker ps -a --filter name=sentinel-risk-api-dev`.

If a build takes time, keep the final success output in the recording. Be ready
to explain every field and rule rather than only reading the command output.
