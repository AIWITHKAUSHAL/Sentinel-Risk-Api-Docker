variable "project_name" {
  description = "Lowercase project name used for the image and container."
  type        = string
  default     = "sentinel-risk-api"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]*$", var.project_name))
    error_message = "project_name must start with a lowercase letter and contain lowercase letters, digits, or hyphens."
  }
}

variable "environment" {
  description = "Environment suffix for local resources."
  type        = string
  default     = "dev"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]*$", var.environment))
    error_message = "environment must start with a lowercase letter and contain lowercase letters, digits, or hyphens."
  }
}

variable "internal_port" {
  description = "Port Uvicorn listens on inside the container."
  type        = number
  default     = 8000

  validation {
    condition     = var.internal_port >= 1024 && var.internal_port <= 65535 && floor(var.internal_port) == var.internal_port
    error_message = "internal_port must be an integer from 1024 to 65535."
  }
}

variable "external_port" {
  description = "Localhost port published by Docker."
  type        = number
  default     = 8000

  validation {
    condition     = var.external_port >= 1024 && var.external_port <= 65535 && floor(var.external_port) == var.external_port
    error_message = "external_port must be an integer from 1024 to 65535."
  }
}
