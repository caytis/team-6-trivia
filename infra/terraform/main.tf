locals {
  tags = { project = "team-6-trivia", managed_by = "terraform", purpose = "school" }
}

resource "azurerm_resource_group" "app" {
  name     = "${var.name}-rg"
  location = var.location
  tags     = local.tags
}
resource "azurerm_virtual_network" "app" {
  name                = "${var.name}-vnet"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  address_space       = ["10.60.0.0/16"]
  tags                = local.tags
}
resource "azurerm_subnet" "app" {
  name                 = "app"
  resource_group_name  = azurerm_resource_group.app.name
  virtual_network_name = azurerm_virtual_network.app.name
  address_prefixes     = ["10.60.1.0/24"]
}
resource "azurerm_network_security_group" "app" {
  name                = "${var.name}-nsg"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  tags                = local.tags
}
resource "azurerm_network_security_rule" "web" {
  name                        = "public-http-https"
  priority                    = 100
  direction                   = "Inbound"
  access                      = "Allow"
  protocol                    = "Tcp"
  source_port_range           = "*"
  destination_port_ranges     = ["80", "443"]
  source_address_prefix       = "Internet"
  destination_address_prefix  = "*"
  resource_group_name         = azurerm_resource_group.app.name
  network_security_group_name = azurerm_network_security_group.app.name
}
resource "azurerm_network_security_rule" "ssh" {
  name                        = "allowlisted-ssh"
  priority                    = 110
  direction                   = "Inbound"
  access                      = "Allow"
  protocol                    = "Tcp"
  source_port_range           = "*"
  destination_port_range      = "22"
  source_address_prefixes     = var.ssh_source_cidrs
  destination_address_prefix  = "*"
  resource_group_name         = azurerm_resource_group.app.name
  network_security_group_name = azurerm_network_security_group.app.name
}
resource "azurerm_public_ip" "app" {
  name                = "${var.name}-ip"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  allocation_method   = "Static"
  sku                 = "Standard"
  domain_name_label   = var.dns_label
  tags                = local.tags
}
resource "azurerm_network_interface" "app" {
  name                = "${var.name}-nic"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  ip_configuration {
    name                          = "app"
    subnet_id                     = azurerm_subnet.app.id
    private_ip_address_allocation = "Dynamic"
    public_ip_address_id          = azurerm_public_ip.app.id
  }
  tags = local.tags
}
resource "azurerm_network_interface_security_group_association" "app" {
  network_interface_id      = azurerm_network_interface.app.id
  network_security_group_id = azurerm_network_security_group.app.id
}
resource "azurerm_storage_account" "backups" {
  name                            = var.backup_storage_name
  resource_group_name             = azurerm_resource_group.app.name
  location                        = azurerm_resource_group.app.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  tags                            = local.tags
  lifecycle { prevent_destroy = true }
}
resource "azurerm_storage_container" "backups" {
  name                  = "trivia-backups"
  storage_account_id    = azurerm_storage_account.backups.id
  container_access_type = "private"
  lifecycle { prevent_destroy = true }
}
resource "azurerm_linux_virtual_machine" "app" {
  name                            = "${var.name}-vm"
  resource_group_name             = azurerm_resource_group.app.name
  location                        = azurerm_resource_group.app.location
  size                            = var.vm_size
  admin_username                  = "trivia-admin"
  disable_password_authentication = true
  network_interface_ids           = [azurerm_network_interface.app.id]
  admin_ssh_key {
    username   = "trivia-admin"
    public_key = trimspace(var.operator_ssh_public_key)
  }
  os_disk {
    name                 = "${var.name}-os"
    caching              = "ReadWrite"
    storage_account_type = "Standard_LRS"
    disk_size_gb         = 32
  }
  source_image_reference {
    publisher = "Canonical"
    offer     = "ubuntu-24_04-lts"
    sku       = "server"
    version   = "latest"
  }
  identity { type = "SystemAssigned" }
  custom_data = base64encode("#cloud-config\n${yamlencode(local.cloud_config)}")
  tags        = local.tags
  depends_on  = [azurerm_network_interface_security_group_association.app]
  lifecycle {
    prevent_destroy = true
    precondition {
      condition     = split(" ", trimspace(var.operator_ssh_public_key))[1] != split(" ", trimspace(var.deploy_ssh_public_key))[1]
      error_message = "Use separate operator and deployment key pairs; GitHub must not receive the administrator key."
    }
    precondition {
      condition     = length(base64decode(base64encode("#cloud-config\n${yamlencode(local.cloud_config)}"))) <= 65535
      error_message = "Azure cloud-init payload must fit the 64 KiB custom-data limit."
    }
  }
}
resource "azurerm_role_assignment" "backup_writer" {
  scope                = azurerm_storage_container.backups.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_linux_virtual_machine.app.identity[0].principal_id
  principal_type       = "ServicePrincipal"
}
