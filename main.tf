resource "docker_image" "sentinel" {
  name         = local.image_name
  keep_locally = false

  build {
    context    = abspath(path.module)
    dockerfile = "Dockerfile"
  }

  triggers = {
    app          = local.app_hash
    dockerfile   = filesha256("${path.module}/Dockerfile")
    dockerignore = filesha256("${path.module}/.dockerignore")
  }
}

resource "docker_container" "sentinel" {
  name    = local.container_name
  image   = docker_image.sentinel.image_id
  restart = "unless-stopped"
  env     = ["PORT=${var.internal_port}"]

  ports {
    internal = var.internal_port
    external = var.external_port
    ip       = "127.0.0.1"
  }

  wait         = true
  wait_timeout = 120
}
