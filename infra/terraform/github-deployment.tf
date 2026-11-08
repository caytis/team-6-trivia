resource "azurerm_user_assigned_identity" "github_deployment" {
  count               = var.github_deployment_repository == null ? 0 : 1
  name                = "${var.name}-github-deploy"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  tags                = local.tags
}

resource "azurerm_federated_identity_credential" "github_main" {
  count     = var.github_deployment_repository == null ? 0 : 1
  name      = "github-main"
  parent_id = azurerm_user_assigned_identity.github_deployment[0].id
  audience  = ["api://AzureADTokenExchange"]
  issuer    = "https://token.actions.githubusercontent.com"
  subject   = var.github_deployment_repository_ids == null ? "repo:${var.github_deployment_repository}:ref:refs/heads/main" : "repo:${split("/", var.github_deployment_repository)[0]}@${var.github_deployment_repository_ids.owner}/${split("/", var.github_deployment_repository)[1]}@${var.github_deployment_repository_ids.repository}:ref:refs/heads/main"
}

resource "azurerm_role_definition" "github_run_command" {
  count       = var.github_deployment_repository == null ? 0 : 1
  name        = "${var.name}-github-run-command"
  scope       = azurerm_resource_group.app.id
  description = "Read VMs and execute action Run Command in the dedicated school app group."
  permissions {
    actions = [
      "Microsoft.Compute/virtualMachines/read",
      "Microsoft.Compute/virtualMachines/runCommand/action",
    ]
  }
  assignable_scopes = [azurerm_resource_group.app.id]
}

resource "azurerm_role_assignment" "github_run_command" {
  count              = var.github_deployment_repository == null ? 0 : 1
  scope              = azurerm_resource_group.app.id
  role_definition_id = azurerm_role_definition.github_run_command[0].role_definition_resource_id
  principal_id       = azurerm_user_assigned_identity.github_deployment[0].principal_id
  principal_type     = "ServicePrincipal"
}
