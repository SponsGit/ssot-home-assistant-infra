#!/bin/sh
sudo docker rm -f dev-ubuntu 2>/dev/null || true
sudo docker run -d \
  --name dev-ubuntu \
  -p 2222:22 \
  -v /volume1/docker/devcontainer/home:/home/dev \
  -v "/volume1/HomeAssistant/SSOT/Home Assistant SSOT":/ssot \
  -v /volume1/docker/devcontainer-build/ssh-config/sshd_config:/etc/ssh/sshd_config \
  -v /volume1/docker/devcontainer-build/authorized_keys:/etc/ssh/authorized_keys \
  -v /volume1/docker/devcontainer/ssh/ssh_host_ed25519_key:/etc/ssh/ssh_host_ed25519_key \
  -v /volume1/@appdata/ContainerManager/all_shares/HomeAssistant/ssot_agent/secrets/ha_root_ed25519:/run/secrets/ha_root_ed25519 \
  -v /volume1/docker/devcontainer/ssh/ssh_host_ed25519_key.pub:/etc/ssh/ssh_host_ed25519_key.pub \
  -v /volume1/docker/devcontainer/ssh/ssh_host_rsa_key:/etc/ssh/ssh_host_rsa_key \
  -v /volume1/docker/devcontainer/ssh/ssh_host_rsa_key.pub:/etc/ssh/ssh_host_rsa_key.pub \
  -v /volume1/docker/devcontainer/ssh/ssh_host_ecdsa_key:/etc/ssh/ssh_host_ecdsa_key \
  -v /volume1/docker/devcontainer/ssh/ssh_host_ecdsa_key.pub:/etc/ssh/ssh_host_ecdsa_key.pub \
  dev-ubuntu:custom
