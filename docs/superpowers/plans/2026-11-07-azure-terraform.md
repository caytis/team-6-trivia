# Azure Terraform Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Create reviewable, locally operated Azure infrastructure for the approved single-VM deployment, without applying resources.

**Architecture:** Separate bootstrap state resources from application infrastructure. Azure Blob holds shared locked state; cloud-init installs host prerequisites and reviewed deployment files. Existing GitHub Actions continues to deploy app images. Operator setup supplies credentials outside Terraform.

**Tech Stack:** Terraform >=1.17.1, AzureRM 4.x, Ubuntu 24.04 x64, cloud-init, existing Docker Compose deployment.

**Spec:** The user's accepted proposal in this chat: `infra/terraform/`, VM/network/disk/IP/backup identity resources, cloud-init, local Azure login and reviewed plans; no automatic infrastructure applies.

## Global Constraints

- Never run apply/destroy or create Azure resources during implementation.
- Keep student subscription, region, VM size, globally unique names and public SSH keys configurable.
- Require explicit SSH source CIDRs; do not default to Internet-wide SSH.
- No passwords, private keys or registry tokens in Terraform/cloud-init.
- Protect VM replacement and backup/state deletion; document persistent-data limitations.
- Preserve current deploy paths, forced-command SSH, protected configuration and deployment opt-in.

## Review Focus

- Production credentials must not appear in cloud-init, plans or state.
- Cloud-init changes force VM replacement; plan must refuse accidental data loss.
- GitHub runner SSH reachability is an explicit operator choice, not a fixed-IP assumption.
- Remote state needs initial provisioning and container-scoped operator permissions.
- Offline validation proves structure/contracts, not subscription quota, costs or live provisioning.

## Tasks

- [x] Add Terraform mock-provider tests for network exposure, backup scope, VM identity, bootstrap integration and unsafe inputs. Observe a deliberate unsafe SSH mutation fail, then restore and pass.
- [x] Implement main and state roots with variables/examples, outputs, protected persistence and cloud-init. Validate/mock-test without Azure credentials.
- [x] Document bootstrap/init/plan/apply and manual production handoff. Add credential-free Terraform checks to CI's required gate.
- [x] Format, validate, test and review. Seven mock plans pass; rendered bootstrap passes ShellCheck/Bash parsing. Live provisioning remains unverified.
- [ ] Commit and push to the existing feature PR; confirm GitHub verification.

Ruling: Require Terraform 1.17.1, matching the installed/tested CLI and pinned CI version, because deterministic plan-time mock overrides need newer test support than the original 1.7 floor.

Ruling: Keep only the small state-store bootstrap root's state local and protected by the operator. The app uses remote locked state; this avoids a circular dependency while documenting the bootstrap-state handoff requirement.
