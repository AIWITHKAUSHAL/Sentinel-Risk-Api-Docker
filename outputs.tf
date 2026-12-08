output "container_id" {
  description = "ID of the Terraform-managed container."
  value       = docker_container.sentinel.id
}

output "api_url" {
  description = "Base URL for the local API."
  value       = local.application_url
}

output "swagger_url" {
  description = "Interactive Swagger UI."
  value       = "${local.application_url}/docs"
}

output "health_url" {
  description = "Health-check endpoint."
  value       = "${local.application_url}/health"
}
