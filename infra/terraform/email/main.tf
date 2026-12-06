# Independent state keeps email provisioning from changing or replacing the VM.
terraform {
  required_version = ">= 1.17.1, < 2.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
  backend "azurerm" {
    use_azuread_auth = true
    use_cli          = true
  }
}

provider "azurerm" {
  subscription_id                 = var.subscription_id
  resource_provider_registrations = "none"
  features {}
}

variable "subscription_id" { type = string }
variable "resource_group_name" { type = string }
variable "vm_principal_id" {
  type        = string
  description = "Existing VM system-assigned managed identity principal ID."
}
variable "name" {
  type    = string
  default = "team6-trivia"
}

resource "azurerm_email_communication_service" "app" {
  name                = "${var.name}-email"
  resource_group_name = var.resource_group_name
  data_location       = "United States"
  tags                = { project = "team-6-trivia", managed_by = "terraform" }
}

resource "azurerm_email_communication_service_domain" "app" {
  name                             = "AzureManagedDomain"
  email_service_id                 = azurerm_email_communication_service.app.id
  domain_management                = "AzureManaged"
  user_engagement_tracking_enabled = false
}

resource "azurerm_communication_service" "app" {
  name                = "${var.name}-mail"
  resource_group_name = var.resource_group_name
  data_location       = "United States"
  tags                = { project = "team-6-trivia", managed_by = "terraform" }
}

resource "azurerm_communication_service_email_domain_association" "app" {
  communication_service_id = azurerm_communication_service.app.id
  email_service_domain_id  = azurerm_email_communication_service_domain.app.id
}

# ACS email Entra authentication uses these management actions. Scope the role
# assignment to this communication resource, not the project/subscription.
resource "azurerm_role_definition" "sender" {
  name        = "${var.name}-email-sender"
  scope       = "/subscriptions/${var.subscription_id}/resourceGroups/${var.resource_group_name}"
  description = "Allow the trivia VM identity to send via its dedicated ACS resource."
  permissions {
    actions = [
      "Microsoft.Communication/CommunicationServices/Read",
      "Microsoft.Communication/CommunicationServices/Write",
    ]
  }
  assignable_scopes = ["/subscriptions/${var.subscription_id}/resourceGroups/${var.resource_group_name}"]
}

resource "azurerm_role_assignment" "sender" {
  scope              = azurerm_communication_service.app.id
  role_definition_id = azurerm_role_definition.sender.role_definition_resource_id
  principal_id       = var.vm_principal_id
  principal_type     = "ServicePrincipal"
}

output "host_environment" {
  value = {
    EMAIL_PROVIDER       = "azure"
    AZURE_EMAIL_ENDPOINT = "https://${azurerm_communication_service.app.hostname}"
    AZURE_EMAIL_FROM     = "DoNotReply@${azurerm_email_communication_service_domain.app.from_sender_domain}"
  }
  description = "Public host settings; no SMTP password or access key is needed."
}
