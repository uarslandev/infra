# The "dev" VM: a remote dev box where coding agents (Claude Code in herdr) keep running while the PC is off.
# No ZFS shares and no homelab secrets: an agent here can only break this VM, which can be recreated at any time
# (code lives in git, tools come from bin/dotfiles).

resource "proxmox_virtual_environment_file" "dev_user_data" {
  node_name    = var.node_name
  datastore_id = "local"
  content_type = "snippets"

  source_raw {
    file_name = "dev-user-data.yaml"
    data = templatefile("${path.module}/templates/user-data.yaml.tftpl", {
      hostname   = "dev"
      admin_user = var.admin_user
      ssh_key    = local.ssh_public_key
    })
  }
}

resource "proxmox_virtual_environment_vm" "dev" {
  name        = "dev"
  description = "Remote dev box (coding agents, Docker). Managed by Terraform."
  tags        = ["terraform", "dev"]
  node_name   = var.node_name
  vm_id       = var.dev_vm.vm_id

  machine       = "q35"
  scsi_hardware = "virtio-scsi-single"
  on_boot       = true
  started       = true

  agent {
    enabled = true
  }

  cpu {
    cores = var.dev_vm.cores
    type  = "host"
  }

  memory {
    dedicated = var.dev_vm.memory_mb
  }

  disk {
    datastore_id = var.vm_datastore
    import_from  = proxmox_download_file.ubuntu_cloud.id
    interface    = "scsi0"
    size         = var.dev_vm.disk_gb
    iothread     = true
    discard      = "on"
    ssd          = true
  }

  network_device {
    bridge = var.network.bridge
  }

  initialization {
    datastore_id      = var.vm_datastore
    user_data_file_id = proxmox_virtual_environment_file.dev_user_data.id

    ip_config {
      ipv4 {
        address = "${var.dev_vm.ip}/${var.network.cidr_suffix}"
        gateway = var.network.gateway
      }
    }

    dns {
      servers = var.network.dns
    }
  }

  operating_system {
    type = "l26"
  }

  serial_device {}

  vga {
    type = "serial0"
  }
}
