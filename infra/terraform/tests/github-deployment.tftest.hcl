mock_provider "azurerm" {
  override_resource {
    target          = azurerm_resource_group.app
    values          = { id = "/subscriptions/11111111-1111-1111-1111-111111111111/resourceGroups/trivia-test-rg" }
    override_during = plan
  }
}
variables {
  subscription_id              = "11111111-1111-1111-1111-111111111111"
  name                         = "trivia-test"
  dns_label                    = "team6-trivia-test"
  backup_storage_name          = "team6triviatestbackups"
  operator_ssh_public_key      = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAICp3jRdmdvFhGD6MXBSvv5JIS2aYmSIKLOP1tSB0oSbp test-only"
  deploy_ssh_public_key        = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEcQjkqUT55m43CqsSbhjIhtF2S8jS5S0YFmAkmJIzee deploy-test-only"
  ssh_source_cidrs             = ["203.0.113.10/32"]
  cost_controls                = null
  github_deployment_repository = null
}

run "disabled_by_default" {
  command = plan
  assert {
    condition     = length(azurerm_user_assigned_identity.github_deployment) == 0 && length(azurerm_role_assignment.github_run_command) == 0
    error_message = "GitHub command access must be explicitly enabled."
  }
}

run "main_only_without_network_permissions" {
  command = plan
  variables { github_deployment_repository = "caytis/team-6-trivia" }
  assert {
    condition     = azurerm_federated_identity_credential.github_main[0].subject == "repo:caytis/team-6-trivia:ref:refs/heads/main" && azurerm_federated_identity_credential.github_main[0].issuer == "https://token.actions.githubusercontent.com" && toset(azurerm_federated_identity_credential.github_main[0].audience) == toset(["api://AzureADTokenExchange"])
    error_message = "Trust must accept only this repository's main branch and Azure audience."
  }
  assert {
    condition     = toset(one(azurerm_role_definition.github_run_command[0].permissions).actions) == toset(["Microsoft.Compute/virtualMachines/read", "Microsoft.Compute/virtualMachines/runCommand/action"]) && azurerm_role_assignment.github_run_command[0].scope == "/subscriptions/11111111-1111-1111-1111-111111111111/resourceGroups/trivia-test-rg"
    error_message = "GitHub may only read VMs and issue Run Command within the dedicated app group."
  }
}

run "reject_wildcard_repository" {
  command = plan
  variables { github_deployment_repository = "caytis/*" }
  expect_failures = [var.github_deployment_repository]
}
