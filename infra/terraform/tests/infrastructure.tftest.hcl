mock_provider "azurerm" {
  override_resource {
    target          = azurerm_public_ip.app
    values          = { fqdn = "team6-trivia-test.westus2.cloudapp.azure.com" }
    override_during = plan
  }
  override_resource {
    target          = azurerm_storage_container.backups
    values          = { id = "/subscriptions/11111111-1111-1111-1111-111111111111/resourceGroups/trivia-test-rg/providers/Microsoft.Storage/storageAccounts/team6triviatestbackups/blobServices/default/containers/trivia-backups" }
    override_during = plan
  }
}

variables {
  bootstrap_site_host          = null
  github_deployment_repository = null
  cost_controls                = null
  subscription_id              = "11111111-1111-1111-1111-111111111111"
  name                         = "trivia-test"
  location                     = "westus2"
  dns_label                    = "team6-trivia-test"
  backup_storage_name          = "team6triviatestbackups"
  operator_ssh_public_key      = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAICp3jRdmdvFhGD6MXBSvv5JIS2aYmSIKLOP1tSB0oSbp test-only"
  deploy_ssh_public_key        = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEcQjkqUT55m43CqsSbhjIhtF2S8jS5S0YFmAkmJIzee deploy-test-only"
  ssh_source_cidrs             = ["203.0.113.10/32"]
}

run "public_web_restricted_ssh" {
  command = plan
  assert {
    condition     = toset(azurerm_network_security_rule.ssh.source_address_prefixes) == toset(["203.0.113.10/32"])
    error_message = "SSH must use the operator-supplied allowlist."
  }
  assert {
    condition     = toset(azurerm_network_security_rule.web.destination_port_ranges) == toset(["80", "443"])
    error_message = "Only the reverse proxy web ports should be public."
  }
  assert {
    condition     = azurerm_linux_virtual_machine.app.identity[0].type == "SystemAssigned" && azurerm_linux_virtual_machine.app.disable_password_authentication
    error_message = "VM needs managed identity and key-only access."
  }
  assert {
    condition     = azurerm_storage_container.backups.container_access_type == "private" && !azurerm_storage_account.backups.allow_nested_items_to_be_public && !azurerm_storage_account.backups.shared_access_key_enabled
    error_message = "Backups must be private and use identity authentication."
  }
  assert {
    condition     = azurerm_role_assignment.backup_writer.role_definition_name == "Storage Blob Data Contributor"
    error_message = "The VM needs only blob backup data access."
  }
  assert {
    condition     = endswith(azurerm_role_assignment.backup_writer.scope, "/storageAccounts/team6triviatestbackups/blobServices/default/containers/trivia-backups")
    error_message = "VM backup permissions must be scoped to the backup container, not the account or subscription."
  }
  assert {
    condition     = strcontains(base64decode(azurerm_linux_virtual_machine.app.custom_data), "/opt/trivia/deploy/ssh-command.sh") && strcontains(base64decode(one([for file in yamldecode(base64decode(azurerm_linux_virtual_machine.app.custom_data)).write_files : file if file.path == "/usr/local/sbin/trivia-bootstrap"]).content), "docker-compose-plugin")
    error_message = "Cloud-init must install the existing deployment interface and Docker."
  }
  assert {
    condition     = alltrue([for file in yamldecode(base64decode(azurerm_linux_virtual_machine.app.custom_data)).write_files : !strcontains(base64decode(file.content), "\r")])
    error_message = "Embedded host files must use Linux line endings even when planning from Windows."
  }
}

run "reject_unrestricted_ssh" {
  command = plan
  variables { ssh_source_cidrs = ["0.0.0.0/0"] }
  expect_failures = [var.ssh_source_cidrs]
}

run "rename_preserves_original_bootstrap_hostname" {
  command = plan
  variables {
    dns_label           = "t6trivia"
    bootstrap_site_host = "original.northcentralus.cloudapp.azure.com"
  }
  assert {
    condition     = azurerm_public_ip.app.domain_name_label == "t6trivia" && strcontains(base64decode(one([for f in yamldecode(base64decode(azurerm_linux_virtual_machine.app.custom_data)).write_files : f if f.path == "/usr/local/sbin/trivia-bootstrap"]).content), "SITE_HOST=original.northcentralus.cloudapp.azure.com")
    error_message = "A live DNS rename must preserve the immutable original bootstrap hostname."
  }
}

run "reject_missing_ssh_allowlist" {
  command = plan
  variables { ssh_source_cidrs = [] }
  expect_failures = [var.ssh_source_cidrs]
}

run "reject_shell_hostname" {
  command = plan
  variables { dns_label = "bad;hostname" }
  expect_failures = [var.dns_label]
}

run "reject_invalid_storage_name" {
  command = plan
  variables { backup_storage_name = "invalid-storage-name" }
  expect_failures = [var.backup_storage_name]
}

run "reject_shared_operator_and_deploy_key" {
  command = plan
  variables {
    deploy_ssh_public_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAICp3jRdmdvFhGD6MXBSvv5JIS2aYmSIKLOP1tSB0oSbp same-key-different-comment"
  }
  expect_failures = [azurerm_linux_virtual_machine.app]
}
