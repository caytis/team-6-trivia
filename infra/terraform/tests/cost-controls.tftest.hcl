mock_provider "azurerm" {
  override_resource {
    target = azurerm_linux_virtual_machine.app
    values = {
      id = "/subscriptions/11111111-1111-1111-1111-111111111111/resourceGroups/trivia-test-rg/providers/Microsoft.Compute/virtualMachines/trivia-test-vm"
    }
    override_during = plan
  }
}
variables {
  github_deployment_repository = null
  cost_controls                = null
  subscription_id              = "11111111-1111-1111-1111-111111111111"
  name                         = "trivia-test"
  dns_label                    = "team6-trivia-test"
  backup_storage_name          = "team6triviatestbackups"
  operator_ssh_public_key      = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAICp3jRdmdvFhGD6MXBSvv5JIS2aYmSIKLOP1tSB0oSbp test-only"
  deploy_ssh_public_key        = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEcQjkqUT55m43CqsSbhjIhtF2S8jS5S0YFmAkmJIzee deploy-test-only"
  ssh_source_cidrs             = ["203.0.113.10/32"]
}
run "deadline_installs_persistent_timer" {
  command = plan
  variables {
    cost_controls = {
      budget_amount = 90
      alert_email   = "operator@example.com"
      budget_start  = "2026-10-01T00:00:00Z"
      budget_end    = "2027-01-01T00:00:00Z"
      shutdown_at   = "2026-12-13T07:00:00Z"
    }
  }
  assert {
    condition     = contains([for file in local.cloud_config.write_files : file.path], "/etc/systemd/system/trivia-expire.timer")
    error_message = "A requested cutoff must install an actual VM deallocation timer."
  }
  assert {
    condition     = strcontains(base64decode(one([for file in local.expiry_files : file if endswith(file.path, ".timer")]).content), "OnCalendar=2026-12-13 07:00:00 UTC\nPersistent=true")
    error_message = "Cutoff must be Dec 13 midnight Mountain, catch missed runs, and never recur daily."
  }
  assert {
    condition     = anytrue([for command in local.cloud_config.runcmd : jsonencode(command) == jsonencode(["systemctl", "enable", "--now", "trivia-expire.timer"])])
    error_message = "The timer must be enabled on the VM."
  }
  assert {
    condition     = strcontains(base64decode(one([for file in local.expiry_files : file if endswith(file.path, ".timer")]).content), "OnBootSec=5min") && strcontains(base64decode(one([for file in local.expiry_files : file if endswith(file.path, ".service")]).content), "2026-12-13T07:00:00Z")
    error_message = "Boot must recover interrupted expiry attempts using an explicit not-before deadline."
  }
  assert {
    condition     = azurerm_consumption_budget_subscription.hosting[0].amount == 90 && azurerm_consumption_budget_subscription.hosting[0].time_grain == "Quarterly" && toset([for n in azurerm_consumption_budget_subscription.hosting[0].notification : n.threshold]) == toset([50, 80, 100]) && alltrue([for n in azurerm_consumption_budget_subscription.hosting[0].notification : n.enabled && n.threshold_type == "Actual" && toset(n.contact_emails) == toset(["operator@example.com"])])
    error_message = "Budget must span both months with actual-spend alerts to the selected recipient."
  }
  assert {
    condition     = toset(one(azurerm_role_definition.self_deallocate[0].permissions).actions) == toset(["Microsoft.Compute/virtualMachines/deallocate/action"]) && azurerm_role_assignment.self_deallocate[0].scope == local.expiry_vm_id
    error_message = "Self-shutdown must have only deallocation permission at its own VM scope."
  }
}

run "disabled_by_default" {
  command = plan
  assert {
    condition     = length(local.expiry_files) == 0 && length(azurerm_consumption_budget_subscription.hosting) == 0 && length(azurerm_role_definition.self_deallocate) == 0 && length(azurerm_role_assignment.self_deallocate) == 0
    error_message = "Generic configurations must not acquire a hidden deadline or spending recipient."
  }
}

run "reject_invalid_budget_dates" {
  command = plan
  variables {
    cost_controls = {
      budget_amount = 90
      alert_email   = "operator@example.com"
      budget_start  = "2026-11-07T00:00:00Z"
      budget_end    = "2026-11-01T00:00:00Z"
      shutdown_at   = "2026-12-13T07:00:00Z"
    }
  }
  expect_failures = [var.cost_controls]
}
