# Automated Linux Server Provisioning and Monitoring on AWS

A small, real project that matches what a systems automation engineer does:

| Tool | What it does here |
|---|---|
| **Terraform** | Creates the cloud server, firewall rules, and alarms from code (Infrastructure as Code) |
| **Ansible** | Configures the server: installs nginx and sets up an automatic health check |
| **Python** | A health check script (disk, memory, CPU load, service status) with automated tests |
| **GitHub Actions** | CI pipeline that runs tests and checks on every change |
| **CloudWatch + SNS** | Sends you an email when CPU is high or the server fails |
| **Runbook** | Step-by-step instructions for responding to each alert (`docs/RUNBOOK.md`) |

**Time:** about 2 to 3 hours the first time.
**Cost:** one tiny server (t3.micro). It may be covered by the AWS free tier or free credits on a new account. If not, it costs a few cents per day. **Run `terraform destroy` when you finish (Part 11) so nothing keeps charging.**

> Be honest on your resume: list this project only after you have completed it yourself. Interviewers will ask you to explain each part, and the cheat sheet in Part 12 helps with that.

---

## Part 0. Before you start
1. An **AWS account** (aws.amazon.com). Sign in to the console.
2. Set a **billing alert** so there are no surprises: in the console search for **Budgets**, create a **monthly cost budget** of 5 USD with an email alert.
3. A free **GitHub account** (github.com).
4. The region used below is **us-east-1 (N. Virginia)**. Keep the console, CloudShell, and the key pair all in the same region.

## Part 1. Create an SSH key pair (your login key)
1. Console search: **EC2**. In the left menu choose **Key Pairs**, then **Create key pair**.
2. Name: `linux-automation-key`. Type: **RSA**. Format: **.pem**. Click **Create**.
3. A file named `linux-automation-key.pem` downloads. Keep it safe and never put it on GitHub.

## Part 2. Open AWS CloudShell and upload the project
CloudShell is a free terminal inside your browser, already logged in to AWS. You do not need to install anything on your computer.

1. Click the **CloudShell icon** (a small terminal symbol) at the top of the AWS console. Wait for the prompt.
2. Menu **Actions, Upload file**. Upload `aws-linux-automation.zip`. Then upload `linux-automation-key.pem` the same way.
3. Run:
```bash
cd ~
unzip aws-linux-automation.zip
chmod 400 ~/linux-automation-key.pem
cd aws-linux-automation
```

## Part 3. Install Terraform in CloudShell
```bash
mkdir -p ~/bin
cd ~
curl -sLo terraform.zip https://releases.hashicorp.com/terraform/1.9.8/terraform_1.9.8_linux_amd64.zip
unzip -o terraform.zip -d ~/bin
echo 'export PATH=$HOME/bin:$HOME/.local/bin:$PATH' >> ~/.bashrc
source ~/.bashrc
terraform version
```
You should see `Terraform v1.9.8`.

## Part 4. Install Ansible in CloudShell
```bash
pip3 install --user ansible-core
ansible --version
```
You should see a version number. If you see "command not found", run `source ~/.bashrc` and try again.

## Part 5. Fill in your settings
1. Find your public IP (this is the IP allowed to log in to the server):
```bash
curl -s https://checkip.amazonaws.com
```
2. Create your settings file:
```bash
cd ~/aws-linux-automation/terraform
cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
```
3. Edit the four lines:
   - `key_name` = `linux-automation-key`
   - `my_ip_cidr` = your IP followed by `/32`, for example `"34.201.10.5/32"`
   - `alert_email` = your real email address
   - `region` = `us-east-1`

   Save in nano with **Ctrl+O**, **Enter**, then exit with **Ctrl+X**.

> Why `/32`? It means "exactly this one IP". Only you can use SSH. This is a basic security practice.

## Part 6. Create the infrastructure with Terraform
```bash
terraform init
terraform plan
terraform apply
```
- `init` downloads the AWS plugin.
- `plan` shows what will be created (about 7 things). Read it.
- `apply` asks `Enter a value:`. Type `yes`.

When it finishes you will see outputs: `public_ip`, `website_url`, `ansible_inventory_line`.

**Check your email** for a message from AWS Notifications and click **Confirm subscription**. Without this you will not receive alarm emails.

## Part 7. Configure the server with Ansible
Wait about 2 minutes after the apply so the server finishes booting. Then:
```bash
cd ~/aws-linux-automation/ansible
echo "[web]" > inventory.ini
terraform -chdir=../terraform output -raw ansible_inventory_line >> inventory.ini
cat inventory.ini
ansible web -m ping
```
You should see `"ping": "pong"`. Now run the playbook:
```bash
ansible-playbook playbook.yml
```
Run it a **second time**. Most tasks should say `ok` instead of `changed`. This is called **idempotency**: running it again does not break or repeat work. Interviewers like this word.

Open the `website_url` from the Terraform output in your browser. You should see "Server configured with Ansible".

## Part 8. Check the health check works
```bash
ssh -i ~/linux-automation-key.pem ec2-user@<public_ip>
sudo systemctl start healthcheck.service
tail -n 3 /var/log/healthcheck.log
systemctl list-timers | grep healthcheck
exit
```
The log shows one JSON line with disk, memory, load, and `"status": "OK"`. The timer runs it every 5 minutes.

## Part 9. Prove the alerts work (take screenshots)
**Test A: service down (health check).**
```bash
ssh -i ~/linux-automation-key.pem ec2-user@<public_ip>
sudo systemctl stop nginx
sudo systemctl start healthcheck.service
tail -n 1 /var/log/healthcheck.log      # shows "nginx": "down" and "status": "CRIT"
```
Now follow `docs/RUNBOOK.md` to fix it (`sudo systemctl start nginx`), run the health check again, and see `OK`.

**Test B: high CPU alarm.** On the server:
```bash
yes > /dev/null &
yes > /dev/null &
```
Wait 10 to 15 minutes. You get an email that alarm `linux-automation-high-cpu` is in **ALARM**. Then stop the load:
```bash
pkill yes
```
About 10 minutes later you get an **OK** email. Take screenshots of the emails and the CloudWatch alarm page (console search **CloudWatch**, then **Alarms**).

## Part 10. Put it on GitHub and see CI run
1. On your own computer, unzip `aws-linux-automation.zip`.
2. On github.com click **New repository**. Name it `aws-linux-automation`. Set it to **Public**. Create it.
3. Click **uploading an existing file** and drag in everything from the unzipped folder. **Do not upload any `.pem` file or `terraform.tfvars`.**
4. **Check the hidden folder:** your repo must contain `.github/workflows/ci.yml`. If it is missing, click **Add file, Create new file**, type `.github/workflows/ci.yml` as the name, paste the contents of that file, and commit.
5. Click the **Actions** tab. Three jobs run: **Python tests**, **YAML and Ansible lint**, **Terraform check**. All should turn green.
6. If one fails, click it, read the red error, and fix it. Send me the error text and I will help.
7. Edit this README on GitHub and add your screenshots and a short "What I learned" section.

## Part 11. Clean up (important)
Take your screenshots first. Then in CloudShell:
```bash
cd ~/aws-linux-automation/terraform
terraform destroy
```
Type `yes`. This deletes the server, firewall rules, and alarms. In the console, also delete the SNS subscription if it remains, and delete the key pair if you do not need it. Check **Billing** the next day to confirm costs are zero.

## Part 12. Resume bullets and interview cheat sheet

**Resume project entry (use only after you finish):**

*Linux Server Automation on AWS | Terraform, Ansible, Python, GitHub Actions, CloudWatch*
- Provisioned an AWS EC2 Linux server, security group, and CloudWatch alarms with Terraform (Infrastructure as Code).
- Configured nginx and a systemd timer health check on Amazon Linux with idempotent Ansible playbooks.
- Wrote a Python health check script (disk, memory, CPU load, service status) with pytest unit tests.
- Built a GitHub Actions CI pipeline running pytest, yamllint, ansible-lint, and terraform validate on every commit.
- Configured SNS email alerts for CPU and status check alarms and wrote an incident runbook; tested both by simulating failures.

Add the GitHub link at the end of the project line.

**Questions you should be able to answer:**
- *What does Terraform do and what is state?* It creates cloud resources from code. The state file records what it created so it knows what to change or delete.
- *What does Ansible do and what is idempotent?* It configures servers over SSH. Running a playbook twice gives the same result and does not repeat completed work.
- *Why restrict SSH to your IP?* Anyone on the internet scans port 22. Only allowing your IP greatly reduces attacks.
- *What is IMDSv2 (`http_tokens = "required"`)?* A safer way for software on the server to read instance metadata. It blocks some credential theft attacks.
- *Why a systemd timer?* It is built into modern Linux, logs through the system, and is easy to check with `systemctl list-timers`.
- *How do the alarms work?* CloudWatch watches a metric (CPU, status check). When it crosses the threshold for the set time, it sends a message to an SNS topic, which emails you.
- *What does CI do here?* On each commit it runs unit tests, lints the YAML and Ansible, and checks that the Terraform code is formatted and valid, so mistakes are caught before they reach a server.
- *What would you improve?* Examples: store Terraform state in S3, add more alarms (disk, memory using the CloudWatch agent), use SSM Session Manager instead of SSH, and add Ansible roles.

## Troubleshooting
| Problem | Fix |
|---|---|
| `terraform: command not found` | Run `source ~/.bashrc` |
| `InvalidKeyPair.NotFound` | The key pair is in a different region. Create it in the region set in `terraform.tfvars` |
| SSH or Ansible times out | Your IP changed (new CloudShell session). Run `curl -s https://checkip.amazonaws.com`, update `my_ip_cidr`, run `terraform apply` |
| `Permission denied (publickey)` | Run `chmod 400 ~/linux-automation-key.pem` and check the key name matches |
| `ansible: command not found` | Run `source ~/.bashrc` or `pip3 install --user ansible-core` again |
| No alarm email | Click **Confirm subscription** in the first email. Check the spam folder |
| Ansible `dnf` errors right after apply | The server is still booting. Wait 2 minutes and run again |
