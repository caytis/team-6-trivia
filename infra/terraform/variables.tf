variable "subscription_id" {
  type        = string
  description = "Exact Azure subscription carrying the approved student credit."
  validation {
    condition     = can(regex("^[0-9a-fA-F-]{36}$", var.subscription_id))
    error_message = "Supply an Azure subscription UUID."
  }
}
variable "name" {
  type        = string
  description = "Resource name prefix."
  default     = "team6-trivia"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,24}$", var.name))
    error_message = "Use 3-25 lowercase letters, numbers or hyphens, starting with a letter."
  }
}
variable "location" {
  type        = string
  description = "Azure region with approved student quota and VM availability."
  default     = "westus2"
  validation {
    condition     = can(regex("^[a-z0-9]+$", var.location))
    error_message = "Use an Azure region code such as westus2."
  }
}
variable "vm_size" {
  type        = string
  description = "Price and check x64 SKU availability before apply; initial school-sized VM."
  default     = "Standard_B1ms"
}
variable "dns_label" {
  type        = string
  description = "Unique public IP DNS label within the chosen region."
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,61}[a-z0-9]$", var.dns_label))
    error_message = "Use a valid lowercase DNS label, 3-63 characters."
  }
}
variable "bootstrap_site_host" {
  type        = string
  default     = null
  description = "Optional original provisioning hostname. Pin this before renaming a live DNS label so its immutable cloud-init payload stays unchanged; update the live app environment separately."
  validation {
    condition     = var.bootstrap_site_host == null ? true : can(regex("^[a-zA-Z0-9][a-zA-Z0-9.-]+$", var.bootstrap_site_host))
    error_message = "Use the original plain hostname, without scheme, port or whitespace."
  }
}
variable "backup_storage_name" {
  type        = string
  description = "Globally unique private backup storage account name."
  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.backup_storage_name))
    error_message = "Use 3-24 lowercase letters/numbers, globally unique."
  }
}
variable "operator_ssh_public_key" {
  type        = string
  description = "Operator public key only. The private key stays on your computer."
  validation {
    condition     = can(regex("^ssh-ed25519 [A-Za-z0-9+/=]+( [^\r\n]+)?$", trimspace(var.operator_ssh_public_key)))
    error_message = "Supply a single-line OpenSSH ed25519 PUBLIC key."
  }
}
variable "deploy_ssh_public_key" {
  type        = string
  description = "Separate GitHub deployment public key; bootstrap installs forced-command restrictions."
  validation {
    condition     = can(regex("^ssh-ed25519 [A-Za-z0-9+/=]+( [^\r\n]+)?$", trimspace(var.deploy_ssh_public_key)))
    error_message = "Supply a single-line OpenSSH ed25519 PUBLIC key."
  }
}
variable "ssh_source_cidrs" {
  type        = list(string)
  description = "Explicit public IPv4 CIDRs for operator and chosen GitHub-runner connectivity. Update before deploying; no fixed GitHub IP is assumed."
  validation {
    condition = length(var.ssh_source_cidrs) > 0 && alltrue([
      for cidr in var.ssh_source_cidrs : can(cidrnetmask(cidr)) && try(tonumber(split("/", cidr)[1]) >= 8, false)
    ])
    error_message = "Supply at least one explicit IPv4 CIDR with prefix /8 or narrower; Internet-wide SSH is refused."
  }
}

variable "cost_controls" {
  description = "Optional subscription alert budget and VM deallocation deadline; neither guarantees a total spending cap."
  type = object({
    budget_amount = number
    alert_email   = string
    budget_start  = string
    budget_end    = string
    shutdown_at   = string
  })
  default = null
  validation {
    condition = var.cost_controls == null ? true : (
      var.cost_controls.budget_amount > 0 &&
      can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.cost_controls.alert_email)) &&
      can(formatdate("YYYY-MM-DD", var.cost_controls.budget_start)) &&
      can(formatdate("YYYY-MM-DD", var.cost_controls.budget_end)) &&
      can(formatdate("YYYY-MM-DD", var.cost_controls.shutdown_at)) &&
      can(regex("T[0-9:]+Z$", var.cost_controls.shutdown_at)) &&
      can(regex("-01T00:00:00Z$", var.cost_controls.budget_start)) &&
      can(regex("-01T00:00:00Z$", var.cost_controls.budget_end)) &&
      try(timecmp(var.cost_controls.budget_start, var.cost_controls.shutdown_at) < 0, false) &&
      try(timecmp(var.cost_controls.shutdown_at, var.cost_controls.budget_end) < 0, false)
    )
    error_message = "Cost controls require a positive budget, valid email, first-of-month UTC budget bounds and a UTC shutdown strictly inside them."
  }
}

variable "github_deployment_repository" {
  type        = string
  default     = null
  description = "Optional exact owner/repo allowed to deploy from main using Azure OIDC and VM Run Command."
  validation {
    condition     = var.github_deployment_repository == null ? true : can(regex("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", var.github_deployment_repository))
    error_message = "Use an exact GitHub owner/repository without a URL or wildcard."
  }
}

variable "github_deployment_repository_ids" {
  type = object({
    owner      = string
    repository = string
  })
  default     = null
  description = "Numeric GitHub owner/repository IDs for immutable OIDC subjects. Null retains the legacy format for repositories that still use it."
  validation {
    condition = var.github_deployment_repository_ids == null ? true : alltrue([
      can(regex("^[1-9][0-9]*$", var.github_deployment_repository_ids.owner)),
      can(regex("^[1-9][0-9]*$", var.github_deployment_repository_ids.repository)),
    ])
    error_message = "Supply both numeric GitHub owner and repository IDs as positive integer strings."
  }
}
