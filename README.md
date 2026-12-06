# Automated Linux Server Provisioning and Monitoring on AWS

A hands-on project where I built a small Linux web server on AWS entirely from code, set up automatic health checks and alerts, and tested that the alerts work. I built it to practice infrastructure as code, configuration management, monitoring, and CI.

## What it does
- **Terraform** creates an EC2 Linux server, a security group (SSH only from my IP), and two CloudWatch alarms that send email through SNS.
- **Ansible** configures the server: installs nginx, deploys a home page, copies a Python health check script, and schedules it every 5 minutes with a systemd timer.
- **Python health check** (`scripts/health_check.py`) reports disk, memory, CPU load, and nginx status as one JSON line, with OK, WARN, or CRIT levels.
- **pytest** tests cover the health check logic (6 tests).
- **GitHub Actions** runs pytest, yamllint, ansible-lint, and Terraform format and validate checks on every push.
- **Runbook** (`docs/RUNBOOK.md`) lists the steps to follow for each alert.

## How it fits together
```
Terraform  ->  AWS: EC2 server + security group + CloudWatch alarms + SNS email
Ansible    ->  server: nginx + health check script + systemd timer
Timer      ->  health_check.py every 5 minutes -> /var/log/healthcheck.log
CloudWatch ->  watches CPU and status checks -> SNS -> email
GitHub Actions -> tests and lints the code on every push
```

## Tech stack
Terraform, Ansible, Python, pytest, Amazon Linux 2023, nginx, systemd, AWS (EC2, CloudWatch, SNS), GitHub Actions

## Project layout
```
terraform/   Infrastructure code (server, firewall, alarms, outputs)
ansible/     Playbook and templates that configure the server
scripts/     Python health check script
tests/       pytest unit tests
docs/        Incident runbook
.github/     CI workflow
```

## How to run it
1. Create an EC2 key pair in AWS. Copy `terraform/terraform.tfvars.example` to `terraform/terraform.tfvars` and fill in your key name, your public IP with `/32`, and your email.
2. Build the infrastructure:
```bash
cd terraform
terraform init
terraform plan
terraform apply
```
3. Confirm the SNS subscription email that AWS sends you.
4. Configure the server:
```bash
cd ../ansible
echo "[web]" > inventory.ini
terraform -chdir=../terraform output -raw ansible_inventory_line >> inventory.ini
ansible web -m ping
ansible-playbook playbook.yml
```
5. Run the tests: `pip install -r requirements-dev.txt` then `pytest -v`
6. Delete everything when finished: `cd terraform && terraform destroy`

## What I tested
- **Service failure:** I stopped nginx on purpose. The health check logged `"nginx": "down"` with status `CRIT`. I restored the service by following the runbook and the status returned to `OK`.
- **CPU alarm:** I ran two CPU-heavy processes. The `high-cpu` alarm entered the ALARM state in CloudWatch. After I stopped them, the alarm returned to OK and the notification email arrived.
- **Idempotency:** running the Ansible playbook a second time made no changes.
- **CI:** all three GitHub Actions jobs pass.

## What I learned
- How Terraform plan, apply, and state work, and why `terraform destroy` makes clean-up easy.
- Why Ansible playbooks should be idempotent, and how to check it.
- My public IP changed between sessions and blocked SSH until I updated the security group rule. Locking SSH to one IP is safer, but it needs updating when the IP changes.
- An SNS email subscription must be confirmed before alarms can send email.
- How a systemd timer runs a script on a schedule and how to read its logs.

## Screenshots
Add your screenshots here (hide any account IDs and email addresses first):
- Website page served by nginx <img width="946" height="310" alt="Screenshot 2026-12-06 003946" src="https://github.com/user-attachments/assets/e4571aa0-8d5b-42fb-86be-d9e2783fd361" />

- CloudWatch alarm in the ALARM state <img width="937" height="246" alt="Screenshot 2026-12-05 172146" src="https://github.com/user-attachments/assets/d306b90f-bf96-4ff2-8298-ed3a09ea18db" />

- Alarm OK email <img width="659" height="172" alt="image" src="https://github.com/user-attachments/assets/67f8ea07-1c4e-41ca-9481-c3d4bbadbf8a" />

- GitHub Actions run with green checks <img width="708" height="239" alt="Screenshot 2026-12-06 003841" src="https://github.com/user-attachments/assets/ea96a0c2-bc2b-4507-bf93-4046c7f84747" />


## Cost note
This runs on one small EC2 instance. Run `terraform destroy` when you finish so nothing keeps running.
