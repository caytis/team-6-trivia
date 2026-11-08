output "vm_host" {
  value       = azurerm_public_ip.app.fqdn
  description = "AZURE_VM_HOST and website hostname after provisioning."
}
output "vm_public_ip" { value = azurerm_public_ip.app.ip_address }
output "operator_ssh" { value = "ssh trivia-admin@${azurerm_public_ip.app.fqdn}" }
output "deploy_user" { value = "trivia-deploy" }
output "backup_storage_account" { value = azurerm_storage_account.backups.name }
output "resource_group" { value = azurerm_resource_group.app.name }

output "github_deployment_variables" {
  description = "Public repository variables for OIDC deployment, not passwords or tokens."
  value = var.github_deployment_repository == null ? null : {
    AZURE_CLIENT_ID       = azurerm_user_assigned_identity.github_deployment[0].client_id
    AZURE_TENANT_ID       = azurerm_user_assigned_identity.github_deployment[0].tenant_id
    AZURE_SUBSCRIPTION_ID = var.subscription_id
    AZURE_RESOURCE_GROUP  = azurerm_resource_group.app.name
    AZURE_VM_NAME         = azurerm_linux_virtual_machine.app.name
  }
}
