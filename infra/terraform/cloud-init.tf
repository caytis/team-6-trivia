locals {
  deployment_files = ["compose.yml", "lib.sh", "release.sh", "backup.sh", "restore.sh", "rollback.sh", "ssh-command.sh"]
  cloud_config = {
    package_update = true
    packages       = ["ca-certificates", "curl", "gnupg", "python3", "gzip", "util-linux", "openssl"]
    groups         = ["docker"]
    users = [
      "default",
      {
        name                = "trivia-deploy"
        groups              = ["docker"]
        shell               = "/bin/bash"
        lock_passwd         = true
        ssh_authorized_keys = ["restrict,command=\"/bin/bash /opt/trivia/deploy/ssh-command.sh\" ${trimspace(var.deploy_ssh_public_key)}"]
      }
    ]
    write_files = concat([
      for name in local.deployment_files : {
        path        = "/opt/trivia/deploy/${name}"
        owner       = "root:root"
        permissions = "0644"
        encoding    = "b64"
        content     = base64encode(replace(file("${path.module}/../../deploy/${name}"), "\r\n", "\n"))
      }
      ], [{
        path        = "/usr/local/sbin/trivia-bootstrap"
        owner       = "root:root"
        permissions = "0700"
        encoding    = "b64"
        content = base64encode(replace(templatefile("${path.module}/bootstrap.sh.tftpl", {
          site_host       = var.bootstrap_site_host != null ? var.bootstrap_site_host : azurerm_public_ip.app.fqdn
          storage_account = var.backup_storage_name
        }), "\r\n", "\n"))
    }], local.expiry_files)
    runcmd = concat([["bash", "/usr/local/sbin/trivia-bootstrap"]], local.cost_controls_enabled ? [
      ["systemctl", "daemon-reload"],
      ["systemctl", "enable", "--now", "trivia-expire.timer"]
    ] : [])
  }
}
