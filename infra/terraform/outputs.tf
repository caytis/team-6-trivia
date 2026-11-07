output "vm_host" {
  value       = azurerm_public_ip.app.fqdn
  description = "AZURE_VM_HOST and website hostname after provisioning."
}
output "vm_public_ip" { value = azurerm_public_ip.app.ip_address }
output "operator_ssh" { value = "ssh trivia-admin@${azurerm_public_ip.app.fqdn}" }
output "deploy_user" { value = "trivia-deploy" }
output "backup_storage_account" { value = azurerm_storage_account.backups.name }
output "resource_group" { value = azurerm_resource_group.app.name }
