# Hosted password recovery email

This independent Terraform root uses the existing project resource group and VM managed identity. It does not manage or replace the VM. Register `Microsoft.Communication` first. Domain provisioning is free; sending email is metered. Azure-managed domains have low initial sending quotas suitable for class demonstrations. No custom DNS records or SMTP credentials are required.

Initialize the same protected Azure Storage backend as the application, with a **different** state key:

```powershell
terraform '-chdir=infra/terraform/email' init `
  '-backend-config=resource_group_name=t6triviastateb5352350-rg' `
  '-backend-config=storage_account_name=t6triviastateb5352350' `
  '-backend-config=container_name=tfstate' `
  '-backend-config=key=trivia-email.tfstate' `
  '-backend-config=subscription_id=b5352350-3f6f-4580-8b5b-c228a662df25'
$env:TF_VAR_subscription_id='b5352350-3f6f-4580-8b5b-c228a662df25'
$env:TF_VAR_resource_group_name='team6-trivia-rg'
$env:TF_VAR_vm_principal_id=az vm show -g team6-trivia-rg -n team6-trivia-vm --query identity.principalId -o tsv
terraform '-chdir=infra/terraform/email' plan '-out=email.tfplan'
terraform '-chdir=infra/terraform/email' apply 'email.tfplan'
terraform '-chdir=infra/terraform/email' output -json host_environment
```

The reviewed initial plan adds six resources and changes/destroys none. The role contains the ACS read/write actions required for Entra email authentication, assigned only on the dedicated Communication Service. The application uses the VM identity; no Azure keys need to be copied to the VM or GitHub. AzureRM nevertheless stores provider-generated resource keys in the protected state, so keep this state private.

Add the three public output values and `PASSWORD_RESET_ORIGIN` to `/etc/trivia/production.env`, preserving its owner `root:trivia-deploy` and mode `0640`. Deploy the branch through normal CI/CD after merging. Verify email delivery using the acceptance checklist in the deployment runbook. Azure accepting a send operation does not prove delivery to the user's inbox.

At semester-end, destroy this email root before deleting the resource group and Terraform backend. Keep the independent email state until its resources have been removed. The VM deallocation timer does not perform this cleanup.

References: [managed domains](https://learn.microsoft.com/en-us/azure/communication-services/quickstarts/email/add-azure-managed-domains), [managed identity permissions](https://learn.microsoft.com/en-us/samples/azure-samples/communication-services-dotnet-quickstarts/email-sample-send-email-with-managed-identity/), [Python email SDK](https://learn.microsoft.com/en-us/python/api/overview/azure/communication-email-readme).
