variable "location" {
  description = "Azure region."
  type        = string
  default     = "canadacentral"
}

variable "name" {
  description = "Short name used in every resource."
  type        = string
  default     = "npnd"

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{2,11}$", var.name))
    error_message = "Use 3 to 12 lowercase letters and digits, starting with a letter."
  }
}

variable "node_size" {
  description = "VM size for the system node pool. Needs at least 2 vCPUs and 4 GB, and not a B-series size."
  type        = string
  default     = "Standard_D2s_v7"
}

variable "node_count" {
  description = "A free account has 4 vCPUs per region: one 2 vCPU node leaves room for the extra node an upgrade adds."
  type        = number
  default     = 1

  validation {
    condition     = var.node_count >= 1 && var.node_count <= 2
    error_message = "Use 1 or 2. More does not fit in 4 vCPUs."
  }
}
