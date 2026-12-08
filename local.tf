locals {
  container_name  = "${var.project_name}-${var.environment}"
  image_name      = "${var.project_name}:${var.environment}"
  application_url = "http://localhost:${var.external_port}"

  # Include paths AND contents: additions, edits, renames, and deletions rebuild.
  app_files = sort(tolist(setsubtract(
    fileset(path.module, "app/**"),
    setunion(
      fileset(path.module, "app/**/__pycache__/**"),
      fileset(path.module, "app/**/*.pyc"),
      fileset(path.module, "app/.venv/**")
    )
  )))
  app_hash = sha256(jsonencode({
    for filename in local.app_files : filename => filesha256("${path.module}/${filename}")
  }))
}
