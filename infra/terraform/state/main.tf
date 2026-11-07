terraform {
  required_version = ">= 1.17.1, < 2.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  subscription_id                 = var.subscription_id
  resource_provider_registrations = "none"
  storage_use_azuread             = true
  features {
    resource_group {
      prevent_deletion_if_contains_resources = true
    }
  }
}

variable "subscription_id" { type = string }
variable "location" {
  type    = string
  default = "westus2"
}
variable "resource_group_location" {
  type        = string
  default     = null
  description = "Optional existing resource-group metadata region; storage still uses location. Avoid replacing an existing group after a regional-policy denial."
}
variable "storage_name" {
  type        = string
  description = "Globally unique name for state storage, separate from app backups."
  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.storage_name))
    error_message = "Use 3-24 lowercase letters/numbers."
  }
}
variable "operator_object_id" {
  type        = string
  description = "Entra object ID of the user running local Terraform, not an email/application ID."
  validation {
    condition     = can(regex("^[0-9a-fA-F-]{36}$", var.operator_object_id))
    error_message = "Supply the signed-in operator's Entra object UUID."
  }
}

resource "azurerm_resource_group" "state" {
  name     = "${var.storage_name}-rg"
  location = coalesce(var.resource_group_location, var.location)
  lifecycle { prevent_destroy = true }
}
resource "azurerm_storage_account" "state" {
  name                            = var.storage_name
  resource_group_name             = azurerm_resource_group.state.name
  location                        = var.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  blob_properties {
    versioning_enabled = true
    delete_retention_policy { days = 14 }
    container_delete_retention_policy { days = 14 }
  }
  lifecycle { prevent_destroy = true }
}
resource "azurerm_storage_container" "state" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.state.id
  container_access_type = "private"
  lifecycle { prevent_destroy = true }
}
resource "azurerm_role_assignment" "operator" {
  scope                = azurerm_storage_container.state.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = var.operator_object_id
  principal_type       = "User"
}

output "application_backend" {
  description = "Nonsecret values to copy into ../backend.hcl."
  value = {
    resource_group_name  = azurerm_resource_group.state.name
    storage_account_name = azurerm_storage_account.state.name
    container_name       = azurerm_storage_container.state.name
    key                  = "trivia-production.tfstate"
    subscription_id      = var.subscription_id
  }
}
