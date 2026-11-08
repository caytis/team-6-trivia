mock_provider "azurerm" {}
variables {
  subscription_id    = "11111111-1111-1111-1111-111111111111"
  storage_name       = "team6triviateststate"
  operator_object_id = "22222222-2222-2222-2222-222222222222"
}
run "private_recoverable_state" {
  command = plan
  assert {
    condition     = azurerm_storage_container.state.container_access_type == "private" && !azurerm_storage_account.state.shared_access_key_enabled && !azurerm_storage_account.state.allow_nested_items_to_be_public
    error_message = "State storage must be private and identity-authenticated."
  }
  assert {
    condition     = azurerm_storage_account.state.blob_properties[0].versioning_enabled && azurerm_storage_account.state.blob_properties[0].delete_retention_policy[0].days == 14
    error_message = "State needs recovery versions and soft delete."
  }
  assert {
    condition     = azurerm_role_assignment.operator.principal_id == "22222222-2222-2222-2222-222222222222" && azurerm_role_assignment.operator.role_definition_name == "Storage Blob Data Contributor"
    error_message = "Only the selected operator should receive state data access."
  }
}

run "retain_group_metadata_in_different_storage_region" {
  command = plan
  variables {
    location                = "westus3"
    resource_group_location = "westus2"
  }
  assert {
    condition     = azurerm_resource_group.state.location == "westus2" && azurerm_storage_account.state.location == "westus3"
    error_message = "Keep existing group metadata unchanged while placing storage in the approved deployment region."
  }
}
