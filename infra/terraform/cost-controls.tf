locals {
  cost_controls_enabled = var.cost_controls != null
  # Build the ID without referencing the VM to avoid a custom_data dependency cycle.
  expiry_vm_id = "/subscriptions/${var.subscription_id}/resourceGroups/${var.name}-rg/providers/Microsoft.Compute/virtualMachines/${var.name}-vm"
  expiry_files = local.cost_controls_enabled ? [
    {
      path        = "/usr/local/sbin/trivia-expire.py"
      owner       = "root:root"
      permissions = "0700"
      encoding    = "b64"
      content     = base64encode(replace(file("${path.module}/deallocate.py"), "\r\n", "\n"))
    },
    {
      path        = "/etc/systemd/system/trivia-expire.service"
      owner       = "root:root"
      permissions = "0644"
      encoding    = "b64"
      content = base64encode(<<-UNIT
        [Unit]
        Description=Deallocate the school project VM at its agreed deadline
        Wants=network-online.target
        After=network-online.target
        StartLimitIntervalSec=0

        [Service]
        Type=oneshot
        ExecStart=/usr/bin/python3 /usr/local/sbin/trivia-expire.py ${local.expiry_vm_id} ${var.cost_controls.shutdown_at}
        Restart=on-failure
        RestartSec=300
        TimeoutStartSec=180
        UNIT
      )
    },
    {
      path        = "/etc/systemd/system/trivia-expire.timer"
      owner       = "root:root"
      permissions = "0644"
      encoding    = "b64"
      content = base64encode(<<-UNIT
        [Unit]
        Description=School project hosting deadline (UTC)

        [Timer]
        OnCalendar=${formatdate("YYYY-MM-DD hh:mm:ss", var.cost_controls.shutdown_at)} UTC
        Persistent=true
        AccuracySec=1min
        OnBootSec=5min
        Unit=trivia-expire.service

        [Install]
        WantedBy=timers.target
        UNIT
      )
    }
  ] : []
}

resource "azurerm_consumption_budget_subscription" "hosting" {
  count           = local.cost_controls_enabled ? 1 : 0
  name            = "${var.name}-hosting"
  subscription_id = "/subscriptions/${var.subscription_id}"
  amount          = var.cost_controls.budget_amount
  time_grain      = "Quarterly"
  time_period {
    start_date = var.cost_controls.budget_start
    end_date   = var.cost_controls.budget_end
  }
  dynamic "notification" {
    for_each = [50, 80, 100]
    content {
      enabled        = true
      operator       = "GreaterThanOrEqualTo"
      threshold      = notification.value
      threshold_type = "Actual"
      contact_emails = [var.cost_controls.alert_email]
    }
  }
}

resource "azurerm_role_definition" "self_deallocate" {
  count       = local.cost_controls_enabled ? 1 : 0
  name        = "${var.name}-self-deallocate"
  scope       = azurerm_resource_group.app.id
  description = "Only permits deallocation; assigned at this VM's scope."
  permissions {
    actions = ["Microsoft.Compute/virtualMachines/deallocate/action"]
  }
  assignable_scopes = [azurerm_resource_group.app.id]
}

resource "azurerm_role_assignment" "self_deallocate" {
  count              = local.cost_controls_enabled ? 1 : 0
  scope              = azurerm_linux_virtual_machine.app.id
  role_definition_id = azurerm_role_definition.self_deallocate[0].role_definition_resource_id
  principal_id       = azurerm_linux_virtual_machine.app.identity[0].principal_id
  principal_type     = "ServicePrincipal"
}
